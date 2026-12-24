# Quant Lab · NBA

Sistema de investigación privada y seguimiento en papel. El primer recorrido registra datos, calcula distribuciones, documenta abstenciones, conserva pronósticos prepartido y los evalúa cuando llega el resultado. No incluye conexión a cuentas, ejecución de apuestas ni recomendaciones de montos.

[Estado y resultados](STATUS.md) · [Especificación](SPECIFICATION.md) · [Arquitectura](ARCHITECTURE.md) · [Fuentes y permisos](docs/FUENTES.md) · [Criterios de aceptación](ROADMAP.md)

[Auditoría del 23 y 24 de diciembre](docs/AUDITORIA.md) · [Matriz de los 20 apartados](docs/CUMPLIMIENTO.md) · [Operación de GitHub Actions](docs/OPERACION.md)

## Ejecución local

Desde la raíz del repositorio en Linux, con Python 3.12 y uv 0.13.9, ejecute lo siguiente. En el espacio de trabajo entregado, el entorno virtual y la base local ya están disponibles.

```bash
uv sync --locked
uv run --frozen python -m quantlab init
uv run --frozen python -m quantlab run
uv run --frozen streamlit run dashboard.py --server.address 127.0.0.1
```

El servidor local escucha en el puerto 8501. También puede usar directamente `.venv/bin/python -m quantlab run`. El modo predeterminado trabaja sin consultar servicios deportivos. Una instalación nueva sin capturas presenta un informe vacío. El código y la base local se mantienen separados para impedir la publicación de datos de proveedores.

Cada ejecución imprime la ruta de `var/reports/<id>/report.md`. El informe JSON incluye contexto, IDs de origen, cobertura, predicciones, calibración, simulaciones y controles. Los Parquet de partidos, fuentes, cobertura y reconstrucción se pueden abrir con `pandas.read_parquet`. Las marcas internas usan UTC y las vistas muestran America/Santiago. La jornada del proveedor se solicita en America/New_York.

## Incorporar datos

1. Para un archivo deportivo autorizado, use `uv run --frozen python -m quantlab run --records /ruta/capturas.json`.
2. Para una transcripción de precios autorizada, use `uv run --frozen python -m quantlab run --prices /ruta/precios.csv` o un archivo JSON. Se pueden combinar las dos opciones. Consulte [formatos, evidencias y validaciones](docs/FUENTES.md).
3. Solo donde se haya confirmado permiso para esas consultas, el adaptador de ESPN admite el siguiente uso. La variable es una declaración operativa y por sí misma no confiere derechos.

```bash
QL_ESPN_AUTHORIZED=1 uv run --frozen python -m quantlab sync --days 22 --summaries
```

`--date AAAA-MM-DD` fija la última fecha deportiva. Se pueden pedir de 1 a 31 días por lote. `--event ID` es repetible. `--summaries` revisa los finales de las últimas 48 horas sin box score y los encuentros de las siguientes 12 horas. Por diseño, el contenido de una consulta posterior puede diferir. No sustituya una captura original por datos descargados posteriormente.

## Reproducir un corte prepartido

El comando `review` lee una base ya migrada con capturas originales. Rechaza fechas futuras, horas sin zona, partidos empezados y calendarios externos discrepantes. Si no había capturas al corte, devuelve una jornada vacía. Escribe derivados en `$QL_HOME/reviews/<huella>/` y deja los pronósticos de la base intactos.

En el espacio privado de la auditoría, la base prepartido está en `var/revision` y la evaluación del día siguiente en `var/settlement`. Estos directorios no se publican. Para reproducir el corte sin el contraste opcional del calendario, ejecute lo siguiente desde la raíz del proyecto.

```bash
QL_HOME="$PWD/var/revision" uv run --frozen python -m quantlab review --date 2026-12-23 --as-of 2026-12-23T22:30:00Z
```

Para contrastar la agenda con un HTML oficial guardado legítimamente antes del corte, añada `--calendar /ruta/agenda.html --calendar-observed 2026-12-23T22:09:20.377266Z` con la hora real de su archivo. Ese sello corresponde a la captura examinada. No sustituya la evidencia prepartido por una descarga posterior. La respuesta original del sitio no se distribuye con el código.

También se pueden comprobar los documentos del paquete de evidencia sin consultar ninguna fuente, sin una base de datos y sin importar el modelo. Desde la raíz, con la evidencia extraída en `evidencia/`, use estos comandos.

```bash
python3 scripts/verify_evidence.py evidencia/lote-previo/report.json evidencia/corte-1930/research.json
python3 scripts/paper_report.py evidencia/corte-1930/research.json evidencia/evaluacion-posterior/report.json
```

El primer script presupone una jornada completa con las mismas fuentes y configuración en ambos documentos. El segundo compara los originales con una exportación posterior que resuelve exactamente esa jornada, sin usar los resultados para calcular pronósticos.

## Configuración y operación

`QL_HOME` elige el directorio privado de trabajo. Por defecto es `var/`. El archivo opcional `$QL_HOME/config.json` admite los campos de [Config](quantlab/config.py). Los valores iniciales son los siguientes.

```json
{
  "seed": 12345, "samples": 10000, "minimum": 5, "horizon_hours": 36,
  "freshness_minutes": 90, "price_minutes": 30,
  "steps": {"evaluate":"08:00","collect":"09:00","refresh":"12:00","model":"15:00","report":"17:00","weekly":"18:00"}
}
```

La aplicación ejecuta un ciclo completo tras cada carga. El planificador también comprueba las tareas pendientes de la fecha chilena, la revisión dominical, la última hora prepartido y las horas 2 a 6 posteriores al inicio. Cada turno tiene clave única. Si se interrumpe tras guardar un informe, el reintento puede regenerar la exportación. No se recuperan automáticamente todos los días de una interrupción prolongada. Para reconstruirlos use lotes por fecha.

El flujo [research.yml](.github/workflows/research.yml) comprueba los turnos dos veces por hora. Los minutos exactos dependen del runner. Sus condiciones exigen rama predeterminada, variables `QL_SCHEDULE_ENABLED=1` y `QL_ESPN_AUTHORIZED=1` y un secreto `QL_DATABASE_URL` con PostgreSQL persistente y `sslmode=verify-full`. La CI se ejecutó en GitHub. El calendario privado no se activó. El runner conserva los informes en PostgreSQL y sus archivos locales son efímeros. No sube capturas a GitHub.

Para un servidor propio use `uv sync --locked --extra postgres` e inyecte una URL SQLAlchemy `postgresql+psycopg` desde el gestor de secretos. Use una base dedicada con TLS verificado y permisos acotados. La primera migración crea tablas, función y triggers. La versión actual requiere permisos de migración en cada arranque con cambios de esquema. SQLite usa un bloqueo de escritor asociado al archivo de base y PostgreSQL un bloqueo consultivo. Mantenga copias de seguridad cifradas y pruebe su restauración antes de operar de forma persistente.

## Pruebas

```bash
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen python -m pytest -q
docker build -t quant-lab:dev .
docker run --rm --network none quant-lab:dev
bash scripts/check_postgres.sh
```

La suite Pytest usa bases temporales, datos sintéticos y respuestas HTTP simuladas. La prueba PostgreSQL requiere Docker, inicia un contenedor efímero sin red externa y no usa la base del propietario. El contenedor de investigación corre como usuario sin privilegios. Monte un volumen privado en `/lab/var` para mantener el estado. En el entorno Cloud con proxy TLS se usó `docker build --secret id=ca,src=/etc/ssl/certs/ca-certificates.crt -t quant-lab:dev .`. El certificado se monta temporalmente durante la instalación.

Para una comprobación visual repetible sobre una jornada con pronósticos, use `uv run --frozen python scripts/check_dashboard.py` con Chromium instalado. El navegador se limita a la aplicación local.

## Lectura responsable

Una frecuencia de aciertos es descriptiva. Las probabilidades del modelo son estimaciones sin calibración prospectiva. Una línea importada requiere evidencia y una coincidencia exacta de entidad. Una lesión ausente, un DNP y un resultado desconocido permanecen distintos. Los supuestos y riesgos se detallan en [Arquitectura](ARCHITECTURE.md).
