# Sistema Integral de Gestión de Clientes, Servicios y Reservas - Software FJ

Proyecto colaborativo desarrollado para la Fase 4 del curso Programación (213023) de la UNAD, implementando Programación Orientada a Objetos en Python, manejo avanzado de excepciones, sistema de logs y simulaciones operativas.

## Integrantes
- DIEGO RAFAEL ABDALA FLOREZ
- JEAN CARLOS REDONDO CUADRADO
- [Compañero 3]
- [Compañero 4]
- [Compañero 5]

## Estructura del Proyecto
- `models/`: Clases abstractas, entidades de Cliente, Servicios (herencia y polimorfismo), Reservas y el gestor del sistema.
  - `entidad_abstracta.py`: clase abstracta base de todas las entidades.
  - `cliente.py`: cliente con datos encapsulados y validados.
  - `servicio.py`: clase abstracta de los servicios.
  - `servicio_salas.py`, `servicio_equipos.py`, `servicio_asesoria.py`: servicios especializados.
  - `reserva.py`: reserva con estados pendiente, confirmada, procesada y cancelada.
  - `gestor_sistema.py`: gestor que guarda clientes, servicios y reservas en listas internas.
- `exceptions/`: Excepciones personalizadas para el control de errores.
- `utils/logger.py`: logger centralizado que escribe en `logs/app.log`.
- `logs/`: Registro de eventos y excepciones del sistema.
- `simulaciones.py`: 17 escenarios válidos e inválidos.
- `main.py`: Script principal que ejecuta todas las simulaciones.

## Ejecución
Requiere Python 3.8 o superior, sin paquetes externos. Desde la carpeta del proyecto:

```bash
python main.py
```

Cada escenario muestra en consola si terminó bien o con un error controlado, y todos los eventos quedan registrados en `logs/app.log`. Ningún error detiene el programa.

## Simulaciones
| # | Escenario | Resultado esperado |
|---|---|---|
| 1 | Cliente válido | OK |
| 2 | Servicio de salas válido | OK |
| 3 | Equipos con impuesto y descuento | OK |
| 4 | Reserva completa | OK |
| 5 | Cliente con documento inválido | DatoInvalidoError |
| 6 | Cliente con correo inválido | DatoInvalidoError |
| 7 | Salas con 0 horas | DatoInvalidoError |
| 8 | Equipos con cantidad 0 | DatoInvalidoError |
| 9 | Asesoría con nivel inexistente | DatoInvalidoError |
| 10 | Procesar reserva sin confirmar | OperacionNoPermitidaError |
| 11 | Cancelar reserva procesada | OperacionNoPermitidaError |
| 12 | Reserva desde el gestor | OK |
| 13 | Cliente duplicado en el gestor | DatoInvalidoError |
| 14 | Reserva sin duración | ParametroFaltanteError |
| 15 | Sala en mantenimiento | ServicioNoDisponibleError |
| 16 | Reserva de servicio inexistente | ReservaInvalidaError (encadenada) |
| 17 | Costo fuera de rango | CalculoInconsistenteError |

## Manejo de excepciones
- Jerarquía propia con la clase base `SoftwareFJError` y seis excepciones hijas.
- Bloques `try/except`, `try/except/else` y `try/except/else/finally` en las simulaciones y en el gestor.
- Encadenamiento de excepciones con `raise ... from` en `Reserva.procesar()` y `GestorSoftwareFJ.crear_reserva()`.
- Registro de todos los eventos y errores en `logs/app.log`.
