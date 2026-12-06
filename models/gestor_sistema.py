from exceptions.excepciones_personalizadas import (  # Importa las excepciones que usa el gestor
    CalculoInconsistenteError,  # Para costos que no tienen sentido
    DatoInvalidoError,  # Para datos con formato o valor incorrecto
    ParametroFaltanteError,  # Para datos obligatorios que no llegaron
    ReservaInvalidaError,  # Para reservas que no se pueden crear o procesar
    ServicioNoDisponibleError,  # Para servicios que no se pueden reservar
    SoftwareFJError,  # Excepción base del sistema
)
from models.cliente import Cliente  # Clase Cliente con sus validaciones
from models.reserva import Reserva  # Clase Reserva con sus estados
from models.servicio import Servicio  # Clase abstracta de los servicios
from utils.logger import configurar_logger  # Logger central que escribe en logs/app.log

logger = configurar_logger()  # Obtiene el logger único del sistema


class GestorSoftwareFJ:
    """Administra clientes, servicios y reservas usando listas internas (sin base de datos)."""

    COSTO_MAXIMO = 50_000_000  # Tope de costo razonable para detectar cálculos inconsistentes

    def __init__(self):
        self._clientes = []  # Lista interna de objetos Cliente
        self._servicios = []  # Lista interna de objetos Servicio
        self._reservas = []  # Lista interna de objetos Reserva
        self._no_disponibles = set()  # Códigos de servicios que no se pueden reservar
        logger.info("Gestor Software FJ iniciado")  # Deja constancia del inicio en el log

    # ------------------------------------------------------------------ clientes
    def registrar_cliente(self, documento, nombre, correo, telefono=""):
        """Crea un cliente y lo agrega a la lista si su documento no está repetido."""
        if self._buscar(self._clientes, str(documento).strip()):  # Revisa si el documento ya existe
            raise DatoInvalidoError(f"Ya existe un cliente con el documento {documento}.")  # Evita duplicados
        cliente = Cliente(documento, nombre, correo, telefono)  # Cliente valida sus propios datos
        self._clientes.append(cliente)  # Guarda el cliente en la lista interna
        logger.info(f"Cliente {cliente.identificador} agregado al gestor")  # Registra el evento
        return cliente  # Devuelve el cliente creado

    # ----------------------------------------------------------------- servicios
    def registrar_servicio(self, servicio):
        """Agrega un servicio ya creado a la lista interna."""
        if not isinstance(servicio, Servicio):  # Solo se aceptan objetos de tipo Servicio
            raise DatoInvalidoError("Solo se pueden registrar objetos de tipo Servicio.")  # Tipo incorrecto
        if self._buscar(self._servicios, servicio.identificador):  # Revisa si el código ya existe
            raise DatoInvalidoError(f"Ya existe un servicio con el código {servicio.identificador}.")  # Duplicado
        self._servicios.append(servicio)  # Guarda el servicio en la lista interna
        logger.info(f"Servicio {servicio.identificador} agregado al gestor")  # Registra el evento
        return servicio  # Devuelve el servicio registrado

    def marcar_no_disponible(self, codigo, motivo="mantenimiento"):
        """Deja un servicio fuera de servicio (por ejemplo, por mantenimiento)."""
        servicio = self._obtener_servicio(codigo)  # Busca el servicio o lanza un error
        self._no_disponibles.add(servicio.identificador)  # Agrega el código al conjunto de no disponibles
        logger.warning(f"Servicio {servicio.identificador} no disponible por {motivo}")  # Advierte en el log

    def marcar_disponible(self, codigo):
        """Vuelve a habilitar un servicio."""
        servicio = self._obtener_servicio(codigo)  # Busca el servicio o lanza un error
        self._no_disponibles.discard(servicio.identificador)  # Lo quita del conjunto de no disponibles
        logger.info(f"Servicio {servicio.identificador} disponible de nuevo")  # Registra el evento

    # ------------------------------------------------------------------ reservas
    def crear_reserva(self, documento=None, codigo_servicio=None, duracion=None, codigo_reserva=None):
        """Crea una reserva pendiente a partir del documento del cliente y el código del servicio."""
        parametros = {"documento": documento, "codigo_servicio": codigo_servicio,  # Agrupa los datos
                      "duracion": duracion, "codigo_reserva": codigo_reserva}  # obligatorios de la reserva
        for nombre, valor in parametros.items():  # Recorre cada dato obligatorio
            if valor is None or str(valor).strip() == "":  # Si el dato no llegó o está vacío
                raise ParametroFaltanteError(f"Falta el parámetro obligatorio '{nombre}' para la reserva.")  # Avisa
        if self._buscar(self._reservas, str(codigo_reserva).strip()):  # Revisa si el código de reserva existe
            raise ReservaInvalidaError(f"Ya existe una reserva con el código {codigo_reserva}.")  # Duplicado
        try:
            cliente = self._obtener_cliente(documento)  # Busca el cliente en la lista interna
            servicio = self._obtener_servicio(codigo_servicio)  # Busca el servicio en la lista interna
        except LookupError as error:  # Si alguno no existe se produce un LookupError
            raise ReservaInvalidaError(f"No se pudo crear la reserva {codigo_reserva}: {error}") from error  # Encadena
        if servicio.identificador in self._no_disponibles:  # Revisa si el servicio está fuera de servicio
            raise ServicioNoDisponibleError(f"El servicio {servicio.nombre} no está disponible en este momento.")
        reserva = Reserva(cliente, servicio, duracion, codigo_reserva)  # Reserva valida la duración
        estimado = servicio.calcular_costo(duracion)  # Calcula el costo antes de aceptar la reserva
        if not 0 < estimado <= self.COSTO_MAXIMO:  # Si el costo no es coherente, la reserva no se guarda
            raise CalculoInconsistenteError(
                f"El costo estimado {estimado} de la reserva {codigo_reserva} está fuera del rango esperado.")
        self._reservas.append(reserva)  # Guarda la reserva en la lista interna
        return reserva  # Devuelve la reserva creada en estado pendiente

    def procesar_reserva(self, codigo_reserva):
        """Confirma y procesa una reserva, validando que el costo sea coherente."""
        reserva = self._obtener_reserva(codigo_reserva)  # Busca la reserva o lanza un error
        try:
            reserva.confirmar()  # Pasa la reserva de pendiente a confirmada
            costo = reserva.procesar()  # Calcula el costo y la deja procesada
            if not 0 < costo <= self.COSTO_MAXIMO:  # Verifica que el costo tenga sentido
                raise CalculoInconsistenteError(
                    f"El costo {costo} de la reserva {codigo_reserva} está fuera del rango esperado.")
        except SoftwareFJError as error:  # Cualquier error propio del sistema
            logger.error(f"Reserva {codigo_reserva} no procesada: {error}")  # Se registra el fallo
            raise  # Se relanza para que la simulación lo muestre
        else:
            logger.info(f"Reserva {codigo_reserva} procesada por el gestor: {costo}")  # Solo si no hubo error
            return costo  # Devuelve el costo final
        finally:
            logger.info(f"Gestor: fin del procesamiento de {codigo_reserva} (estado {reserva.estado})")  # Siempre

    # ---------------------------------------------------------------- consultas
    def resumen(self):
        """Devuelve un texto con el total de clientes, servicios y reservas por estado."""
        estados = {}  # Diccionario para contar reservas por estado
        for reserva in self._reservas:  # Recorre todas las reservas
            estados[reserva.estado] = estados.get(reserva.estado, 0) + 1  # Suma una al estado correspondiente
        detalle = ", ".join(f"{estado}: {total}" for estado, total in estados.items()) or "sin reservas"  # Texto
        return (f"{len(self._clientes)} clientes, {len(self._servicios)} servicios, "  # Arma el resumen
                f"{len(self._reservas)} reservas ({detalle})")

    # ---------------------------------------------------------- métodos internos
    @staticmethod
    def _buscar(lista, identificador):
        """Devuelve la entidad con ese identificador o None si no existe."""
        for entidad in lista:  # Recorre la lista recibida
            if entidad.identificador == identificador:  # Compara el identificador
                return entidad  # La encontró
        return None  # No la encontró

    def _obtener_cliente(self, documento):
        cliente = self._buscar(self._clientes, str(documento).strip())  # Busca por documento
        if cliente is None:  # Si no existe
            raise LookupError(f"no existe el cliente con documento {documento}")  # Error técnico de búsqueda
        return cliente  # Devuelve el cliente encontrado

    def _obtener_servicio(self, codigo):
        servicio = self._buscar(self._servicios, str(codigo).strip())  # Busca por código
        if servicio is None:  # Si no existe
            raise LookupError(f"no existe el servicio con código {codigo}")  # Error técnico de búsqueda
        return servicio  # Devuelve el servicio encontrado

    def _obtener_reserva(self, codigo):
        reserva = self._buscar(self._reservas, str(codigo).strip())  # Busca por código
        if reserva is None:  # Si no existe
            raise ReservaInvalidaError(f"No existe la reserva {codigo}.")  # Error del dominio
        return reserva  # Devuelve la reserva encontrada
