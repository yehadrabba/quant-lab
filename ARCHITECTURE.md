# Arquitectura · versión 3.0, entrega incremental

El sistema es una aplicación Python por lotes. Los agentes son componentes deterministas que intercambian modelos Pydantic y registros versionados. Todo se ejecuta localmente o en un runner independiente. El dashboard lee la base. Ningún componente tiene acceso a cuentas de apuestas.

1. El supervisor abre una ejecución identificable y coordina la exclusión mutua. El recolector consulta por fecha deportiva o importa ficheros locales. Conserva el origen, momento de observación y huella de cada respuesta.
2. Persistencia aplica migraciones Alembic sobre SQLAlchemy. SQLite sirve al desarrollo. PostgreSQL es la alternativa para persistencia compartida. Los cambios en hechos se anexan. Las observaciones se seleccionan según el corte temporal.
3. Contexto distingue rotación observada de plantilla confirmada. Las características dependen de datos que ya estaban disponibles al corte. La cobertura incluye ausencias y mercados sin oferta. Los modelos entregan distribuciones y metadatos.
4. Auditoría independiente recalcula invariantes antes de guardar. Evaluación y seguimiento contrastan predicciones con finales posteriores. Mantenimiento registra incidentes y propuestas sin editar código en producción.
5. El informe, Parquet y Streamlit son vistas derivadas. Las ejecuciones sintéticas viven solo en pruebas. Los backtests reconstruidos llevan su propio identificador y no se presentan como predicciones registradas en su día.

## Frontera entre deportes

Compartir verificación de entradas, relojes, registro de capturas, conexión, orquestación, criterios de validación y exportación. Cada deporte define su catálogo de familias, estados de juego, normalización, variables y distribución. En fútbol harán falta convocatorias, suplentes, árbitros, contexto de copa y procesos específicos para goles, xG, tiros, córners, atajadas, tarjetas y mitades. No reutilizar el modelo de puntos de NBA.

El estado de verificación de cada capa figura en STATUS.md.
