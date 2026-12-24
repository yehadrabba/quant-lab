# Operación diaria sin computador personal

La [integración continua](../.github/workflows/ci.yml) y el [ciclo de investigación](../.github/workflows/research.yml) tienen propósitos separados. El segundo funciona en runners alojados en GitHub y necesita persistencia externa. El calendario de producción permanece inactivo en esta entrega. La rama predeterminada observada no contiene los workflows. Se verificaron las ejecuciones de CI de [push](https://github.com/yehadrabba/quant-lab/actions/runs/51608299074) y [pull request](https://github.com/yehadrabba/quant-lab/actions/runs/51608351929). No se pudo confirmar la configuración de las variables ni la existencia del secreto, por restricciones de la API. No se consultaron valores de secretos.

## Controles revisados

- La CI se solicita en push y pull request. Usa Python 3.12, uv 0.13.9, resolución bloqueada, Ruff, Pytest, construcción de imagen, lote sin red y PostgreSQL efímero para doble carga y protección de originales. El chequeo de navegador real es local y separado. La suite en CI incluye Streamlit AppTest.
- Ambos workflows piden `contents: read` y deshabilitan la persistencia de credenciales de checkout. No publican capturas ni informes privados. Las acciones de checkout y configuración de Python usan la versión principal v6. Conviene fijar revisiones inmutables después de comprobar su procedencia.
- El planificador se solicita a los minutos 00 y 30 UTC. La lógica Python decide los turnos vencidos en America/Santiago y aplica cambios de horario de verano. GitHub puede retrasar o descartar ejecuciones. Se eliminó el retraso fijo de siete minutos de la configuración anterior. No hay garantía de puntualidad.
- El job exige una rama real que coincida con la predeterminada, ambas variables de habilitación y PostgreSQL. El secreto se inyecta solo en el paso del proceso. [check_scheduler.py](../scripts/check_scheduler.py) analiza el DSN sin imprimirlo. Rechaza una URL vacía, SQLite, conexiones sin host o base, claves de destino alternativas y TLS sin `sslmode=verify-full`.
- Una sola ejecución de investigación concurrente, sin cancelar la activa, límite de 25 minutos y bloqueo consultivo PostgreSQL. La clave lógica del turno previene repetir un trabajo terminado. Un fallo parcial conserva capturas válidas previas. Los reintentos no cambian la hora de los datos originales.
- La base conserva informes JSON, predicciones, evaluaciones y hechos. Parquet, Markdown, caché y archivos locales del runner desaparecen al terminar. El dashboard no queda alojado automáticamente.

## Turnos predeterminados de Santiago

| Hora o ventana | Proceso |
|---|---|
| 08:00 | Recoger finales recientes y evaluar registros |
| 09:00 | Ingesta inicial |
| 12:00 | Actualización |
| 15:00 | Modelo con actualización de resúmenes |
| 17:00 | Informe principal con actualización de resúmenes |
| Últimos 60 minutos antes del evento | Una revalidación por grupo de encuentros con la misma hora |
| De 2 a 6 horas después del inicio | Turnos por antigüedad para partidos aún pendientes o en curso |
| Domingo a las 18:00 | Reevaluación de rendimiento y deriva |

Cada turno ejecuta el ciclo completo con distinta selección de entradas. Los horarios diarios están en `Config.steps`. La revisión semanal reutiliza la evaluación acumulada. La omisión de un día entero requiere recuperar las fechas concretas sin retrotraer los recibos. Si no hay programación previamente conocida no se puede garantizar el turno previo. No hay tarea automática de Betano.

## Requisitos antes de activar

1. Revisar y aceptar el PR mediante el proceso normal del repositorio. Verificar Actions habilitado, política de uso de acciones, presupuesto para hasta 48 activaciones diarias y permisos de salida al proveedor y a la base. Confirmar CI en el commit revisado.
2. Obtener derechos de consulta, conservación y uso recurrente de ESPN o adaptar el recolector a un proveedor autorizado. No habilitar la bandera de ESPN para otra fuente. Registrar límites y retención.
3. Aprovisionar PostgreSQL dedicado, restringir acceso y configurar TLS verificable y copias cifradas. La aplicación requiere privilegios de creación de esquema, tablas, función y triggers en la migración. Probar el rol mínimo, la restauración y la rotación del secreto antes de persistir datos. Un runner efímero inicia una base vacía si la base externa aún no contiene el historial. Migrar solo registros autorizados con sus sellos originales.
4. Guardar `QL_DATABASE_URL` en GitHub Actions Secrets. Utilizar esquema `postgresql+psycopg`, nombre DNS verificable, base explícita, `sslmode=verify-full` y raíz de confianza disponible en el runner. Para certificados públicos y libpq compatible, `sslrootcert=system` permite usar el almacén del sistema. La comprobación sintáctica no prueba el certificado. La verificación real corresponde al cliente al conectar.
5. Solo con derechos confirmados, establecer `QL_ESPN_AUTHORIZED=1`. La variable `QL_SCHEDULE_ENABLED=1` habilita tanto el disparo manual como el programado. Cambiarla cuando se autorice la operación. Un ensayo previo aislado puede ejecutar el lote sin red y la prueba PostgreSQL descritos en el README.
6. Verificar la primera ejecución y su repetición. Comparar sellos de captura y recepción, confirmar persistencia entre runners y ausencia de duplicados. Vigilar duración, fallos del proveedor, retrasos y crecimiento de la base. Para suspender el planificador, desactivar `QL_SCHEDULE_ENABLED`. Un trabajo ya iniciado requiere control independiente.

Los esquemas YAML se comprobaron con `check-jsonschema --builtin-schema vendor.github-workflows .github/workflows/*.yml`. GitHub completó la CI, incluida la construcción de la imagen y la prueba PostgreSQL. Falta ejecutar el ciclo privado con la infraestructura persistente y autorización del proveedor.
