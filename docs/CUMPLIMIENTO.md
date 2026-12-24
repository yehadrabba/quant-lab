# Matriz de cumplimiento · Quant Lab v3.0

Se examinaron 289 requisitos de los veinte apartados. Cada fila reproduce una viñeta o un párrafo normativo de [SPECIFICATION.md](../SPECIFICATION.md). Las instrucciones introductorias y los nombres de los agentes se aplican a las filas que les siguen. Si una parte exigible falta, el conjunto se clasifica como parcial. El alcance de cada prueba se indica en su fila.

La verificación corresponde al comportamiento ensayado y se distingue de la disponibilidad de datos reales. La evaluación del 24 de diciembre resolvió 15 originales. Una jornada no basta para validar el rendimiento prospectivo. Las referencias de código sin prefijo se ubican en quantlab. Véanse también [auditoría](AUDITORIA.md) y [versión filtrable](cumplimiento.csv).

| Apartado | Implementado y verificado | Parcial | Pendiente | Bloqueado |
|---|---:|---:|---:|---:|
| 1. Misión y responsabilidad | 2 | 3 | 0 | 0 |
| 2. Principios obligatorios | 9 | 2 | 0 | 0 |
| 3. Arquitectura tecnológica | 14 | 1 | 0 | 1 |
| 4. Adquisición automática de datos NBA | 3 | 15 | 1 | 4 |
| 5. Adquisición de cuotas | 16 | 2 | 0 | 2 |
| 6. Base de datos histórica | 15 | 2 | 0 | 0 |
| 7. Feature engineering NBA | 7 | 12 | 4 | 0 |
| 8. Cobertura exhaustiva | 14 | 3 | 1 | 0 |
| 9. Motor probabilístico | 6 | 2 | 5 | 0 |
| 10. Simulación Monte Carlo | 2 | 8 | 2 | 0 |
| 11. Evaluación cuantitativa de mercados | 7 | 3 | 0 | 0 |
| 12. Arquitectura de agentes | 6 | 4 | 0 | 0 |
| 13. Backtesting y aprendizaje | 13 | 3 | 0 | 0 |
| 14. Dashboard | 13 | 3 | 0 | 0 |
| 15. Automatización operativa | 2 | 11 | 0 | 0 |
| 16. Seguridad | 10 | 1 | 0 | 0 |
| 17. Extensión futura a fútbol | 1 | 5 | 10 | 0 |
| 18. Pruebas y criterios de aceptación | 19 | 0 | 0 | 0 |
| 19. Estrategia de implementación | 9 | 1 | 0 | 0 |
| 20. Entregables de cada iteración | 10 | 0 | 0 | 0 |
| **Total** | 178 | 81 | 23 | 7 |

## 1. Misión y responsabilidad

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [01.01](../SPECIFICATION.md#L5) | Actúa como arquitecto de software senior, ingeniero de datos, especialista en estadística deportiva, ML Engineer, MLOps Engineer y desarrollador principal de Quant Lab. | Parcial | Pipeline NBA funcional en local. Faltan operación remota, cobertura continua y fútbol. |
| [01.02](../SPECIFICATION.md#L7) | Construye un sistema autónomo de investigación cuantitativa deportiva, comenzando por NBA y dejando una arquitectura extensible a fútbol. | Parcial | Pipeline NBA funcional en local. Faltan operación remota, cobertura continua y fútbol. |
| [01.03](../SPECIFICATION.md#L9) | El propietario del producto no debe intervenir en tareas rutinarias de programación, búsqueda de datos, comparación de alternativas o detección de errores. | Parcial | Pipeline NBA funcional en local. Faltan operación remota, cobertura continua y fútbol. |
| [01.04](../SPECIFICATION.md#L11) | No construyas únicamente una demostración. Diseña una arquitectura integral, modular, extensible y reproducible. Implementa incrementalmente sus componentes, verificando cada entrega mediante pruebas. | Implementado y verificado | Código modular, migraciones y suite reproducible. Ver README y tests. |
| [01.05](../SPECIFICATION.md#L13) | El sistema funcionará exclusivamente en modo investigación y paper tracking, sin ejecución de apuestas ni operaciones monetarias. | Implementado y verificado | Inspección de adaptadores y CLI. Solo GET deportivo, entrada local y liquidación en papel. |

## 2. Principios obligatorios

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [02.01](../SPECIFICATION.md#L17) | No inventar estadísticas, cuotas, noticias, lesiones, resultados ni probabilidades. | Implementado y verificado | review.py y reporting.py separan capturas, abstenciones, simulaciones y evidencia faltante. |
| [02.02](../SPECIFICATION.md#L18) | Distinguir información verificada, estimaciones, hipótesis y datos faltantes. | Implementado y verificado | review.py y reporting.py separan capturas, abstenciones, simulaciones y evidencia faltante. |
| [02.03](../SPECIFICATION.md#L19) | Priorizar calidad de evidencia sobre cantidad de resultados. | Implementado y verificado | review.py y reporting.py separan capturas, abstenciones, simulaciones y evidencia faltante. |
| [02.04](../SPECIFICATION.md#L20) | Mantener trazabilidad completa de las fuentes. | Parcial | Huellas y tiempos disponibles. Falta firma externa, historia completa y respaldo automático de precios. |
| [02.05](../SPECIFICATION.md#L21) | No confundir frecuencia histórica con probabilidad predictiva. | Implementado y verificado | features.frequency conserva hits/n y models.player_projection regulariza aparte. |
| [02.06](../SPECIFICATION.md#L22) | No utilizar información posterior al momento de una predicción. | Implementado y verificado | test_cutoff_reproduction_read_only y test_strict_walk_forward. Reconstrucción posterior rotulada aparte. |
| [02.07](../SPECIFICATION.md#L23) | No declarar completo un componente que no haya sido probado. | Implementado y verificado | STATUS distingue alcance real y ensayos sintéticos. |
| [02.08](../SPECIFICATION.md#L24) | Detectar y corregir errores autónomamente. | Parcial | MaintenanceAgent registra fallos. Diagnóstico y reparación de código ocurrieron durante esta auditoría. |
| [02.09](../SPECIFICATION.md#L25) | No detener el análisis por haber alcanzado una cuota objetivo. | Implementado y verificado | Bucle de todos los partidos sin objetivo económico. Se recorrieron 15. |
| [02.10](../SPECIFICATION.md#L26) | Mantener resultados reproducibles mediante configuración, versiones, semillas y registros de ejecución. | Implementado y verificado | Config, huella de implementación, uv.lock, registros y semilla. Pruebas de repetición. |
| [02.11](../SPECIFICATION.md#L27) | No asumir que un modelo más complejo es necesariamente superior. | Implementado y verificado | Comparación de dos referencias binarias y dos leyes de conteo sin promoción. |

## 3. Arquitectura tecnológica

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [03.01](../SPECIFICATION.md#L33) | Python 3.12. | Implementado y verificado | pyproject.toml y uv.lock. Ejecución en 3.12 con SQLite, contratos y migraciones 0001–0002. |
| [03.02](../SPECIFICATION.md#L34) | Pandas, NumPy, SciPy y scikit-learn. | Implementado y verificado | pyproject.toml y uv.lock. Ejecución en 3.12 con SQLite, contratos y migraciones 0001–0002. |
| [03.03](../SPECIFICATION.md#L35) | Pydantic para validación de datos. | Implementado y verificado | pyproject.toml y uv.lock. Ejecución en 3.12 con SQLite, contratos y migraciones 0001–0002. |
| [03.04](../SPECIFICATION.md#L36) | SQLAlchemy y Alembic. | Implementado y verificado | pyproject.toml y uv.lock. Ejecución en 3.12 con SQLite, contratos y migraciones 0001–0002. |
| [03.05](../SPECIFICATION.md#L37) | SQLite o DuckDB para desarrollo inicial. | Implementado y verificado | pyproject.toml y uv.lock. Ejecución en 3.12 con SQLite, contratos y migraciones 0001–0002. |
| [03.06](../SPECIFICATION.md#L38) | PostgreSQL como alternativa de producción. | Implementado y verificado | scripts/check_postgres.sh con PostgreSQL 16 aislado. Verifica compatibilidad, no alta disponibilidad. |
| [03.07](../SPECIFICATION.md#L39) | Parquet para almacenamiento analítico. | Implementado y verificado | Relectura de las vistas de reporting.export y review. |
| [03.08](../SPECIFICATION.md#L40) | Playwright para adquisición autorizada mediante navegador. | Bloqueado | Playwright probado solo en localhost. Permiso de navegación para precios sin verificar. |
| [03.09](../SPECIFICATION.md#L41) | Streamlit y Plotly para dashboard. | Implementado y verificado | scripts/check_dashboard.py recorrió seis pestañas en Chromium. |
| [03.10](../SPECIFICATION.md#L42) | Pytest para pruebas. | Implementado y verificado | Pytest y Ruff ejecutados en la rama. |
| [03.11](../SPECIFICATION.md#L43) | Ruff para calidad de código. | Implementado y verificado | Pytest y Ruff ejecutados en la rama. |
| [03.12](../SPECIFICATION.md#L44) | Docker para ejecución reproducible. | Implementado y verificado | Construcción con CA temporal y ejecución sin red. |
| [03.13](../SPECIFICATION.md#L45) | GitHub Actions para integración continua y ejecución programada. | Parcial | CI superada en GitHub en la rama y el PR. Calendario de investigación sin activación. |
| [03.14](../SPECIFICATION.md#L47) | Evaluar dependencias adicionales únicamente cuando exista una justificación técnica. | Implementado y verificado | docs/DEPENDENCIAS.md documenta usos y licencias principales. |
| [03.15](../SPECIFICATION.md#L49) | Estructurar el repositorio en módulos independientes para configuración, adquisición, persistencia, características predictivas, modelos, simulaciones, evaluación, agentes, backtesting, reporting, dashboard, monitoring y tests. | Implementado y verificado | Inventario de Git, directorio quantlab y documentación raíz. |
| [03.16](../SPECIFICATION.md#L51) | Crear AGENTS.md, SPECIFICATION.md, ARCHITECTURE.md, README.md, ROADMAP.md y STATUS.md. | Implementado y verificado | Inventario de Git, directorio quantlab y documentación raíz. |

## 4. Adquisición automática de datos NBA

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [04.01](../SPECIFICATION.md#L55) | Investigar, implementar y validar fuentes deportivas autorizadas. | Parcial | ESPN técnicamente operativo. Sin licencia recurrente acreditada. |
| [04.02](../SPECIFICATION.md#L59) | NBA Stats. | Bloqueado | Restricciones de NBA.com §9. Sin base automatizada de NBA Stats autorizada. |
| [04.03](../SPECIFICATION.md#L60) | NBA Injury Report oficial. | Bloqueado | Página e índice verificados. PDF de ak-static.cms.nba.com bloqueado por el proxy. |
| [04.04](../SPECIFICATION.md#L61) | ESPN. | Implementado y verificado | Scoreboard y Summary reales. Ver docs/AUDITORIA.md. Alcance puntual. |
| [04.05](../SPECIFICATION.md#L62) | Basketball Reference. | Bloqueado | Restricciones en robots y falta de autorización para las rutas de interés. |
| [04.06](../SPECIFICATION.md#L63) | nba_api. | Parcial | Cliente evaluado como opción. Sin prueba operativa ni permiso adicional por instalarlo. |
| [04.07](../SPECIFICATION.md#L64) | Otras fuentes documentadas y autorizadas cuando sean necesarias. | Implementado y verificado | Contraste local y puntual del calendario público de NBA.com en acquisition/calendar.py. |
| [04.08](../SPECIFICATION.md#L68) | Calendario completo. | Parcial | 22 fechas, sin prueba de temporada íntegra. |
| [04.09](../SPECIFICATION.md#L69) | Partidos pendientes, en curso y finalizados. | Parcial | Previos y finales reales. En curso y aplazado solo con fixtures. |
| [04.10](../SPECIFICATION.md#L70) | Plantillas actualizadas. | Parcial | Historial de participación, titularidad y DNP. Sin convocatoria certificada ni sustituciones. |
| [04.11](../SPECIFICATION.md#L71) | Titulares y rotaciones. | Parcial | Historial de participación, titularidad y DNP. Sin convocatoria certificada ni sustituciones. |
| [04.12](../SPECIFICATION.md#L72) | Lesiones y disponibilidad. | Parcial | ESPN en 15 juegos. Falta conciliación oficial de disponibilidad. |
| [04.13](../SPECIFICATION.md#L73) | Game logs individuales y colectivos. | Parcial | Histórico de equipo parcial. Solo 24 finales con datos individuales. |
| [04.14](../SPECIFICATION.md#L74) | Box scores. | Implementado y verificado | 24 box scores reales conciliados con marcadores. Alcance de la función de ingesta. |
| [04.15](../SPECIFICATION.md#L75) | Play-by-play cuando esté disponible. | Bloqueado | Sin licencia de almacenamiento de jugadas verificada. |
| [04.16](../SPECIFICATION.md#L76) | Estadísticas avanzadas. | Parcial | Minutos observados. Posesiones, uso y ratings aproximados a partir del box score. |
| [04.17](../SPECIFICATION.md#L77) | Minutos y posesiones. | Parcial | Minutos observados. Posesiones, uso y ratings aproximados a partir del box score. |
| [04.18](../SPECIFICATION.md#L78) | Historial de enfrentamientos. | Parcial | team_context limita cruces a fase, temporada y muestra. |
| [04.19](../SPECIFICATION.md#L79) | Descanso, viajes y back-to-back. | Parcial | Descanso y B2B observados. Viajes sin fuente. |
| [04.20](../SPECIFICATION.md#L80) | Noticias deportivas relevantes. | Pendiente | Sin adaptador de noticias. |
| [04.21](../SPECIFICATION.md#L81) | Cambios de entrenador, equipo, titularidad y rol. | Parcial | Cambios de titularidad y etapa de equipo. Sin entrenador ni rol táctico. |
| [04.22](../SPECIFICATION.md#L83) | Implementar validación cruzada, caché, reintentos limitados, rate limiting, detección de esquemas modificados y control de datos obsoletos. | Parcial | Cache, reintentos y esquemas probados. Contraste independiente solo de la jornada. |
| [04.23](../SPECIFICATION.md#L85) | Cada dato debe conservar fuente, fecha, hora de captura y estado de validación. | Parcial | Fuentes con reloj, huella y validación de estructura. Estado por hecho y versiones completas pendientes. |

## 5. Adquisición de cuotas

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [05.01](../SPECIFICATION.md#L89) | La disponibilidad de precios reales es un requisito crítico para el paper tracking. | Bloqueado | Cero precios reales confirmados. El proxy denegó la comprobación de reglas de Betano. |
| [05.02](../SPECIFICATION.md#L91) | Investigar la disponibilidad de fuentes autorizadas para consultar cuotas de Betano Chile. | Implementado y verificado | Comprobación HTTP repetida y revisión de alternativas en docs/FUENTES.md. |
| [05.03](../SPECIFICATION.md#L93) | Evaluar Playwright para navegación de solo lectura cuando las condiciones del sitio lo permitan. | Bloqueado | No se acreditaron condiciones de uso automatizado. Sin navegación en el operador. |
| [05.04](../SPECIFICATION.md#L95) | No eludir CAPTCHA, restricciones geográficas, autenticación, controles de acceso ni mecanismos antibots. No utilizar credenciales personales ni automatizar transacciones. | Implementado y verificado | Sin sesiones personales ni transacciones. Se respetó el rechazo de acceso. |
| [05.05](../SPECIFICATION.md#L99) | Fuentes autorizadas de precios. | Parcial | PriceSource y LocalPrices disponibles. Falta un proveedor con permiso de uso continuo. |
| [05.06](../SPECIFICATION.md#L100) | Importación CSV y JSON. | Implementado y verificado | CSV y JSON probados. Registro transcrito con evidence, sin OCR. |
| [05.07](../SPECIFICATION.md#L101) | Importación manual de capturas o registros. | Implementado y verificado | CSV y JSON probados. Registro transcrito con evidence, sin OCR. |
| [05.08](../SPECIFICATION.md#L102) | Datos simulados exclusivamente para pruebas. | Implementado y verificado | Fixtures sintéticos en tests y prueba PostgreSQL aislada. Base de investigación sin cuotas simuladas. |
| [05.09](../SPECIFICATION.md#L106) | Evento. | Implementado y verificado | Price, ingest_prices y quotes_at. Validación, historial y retirada comprobados con datos de prueba. |
| [05.10](../SPECIFICATION.md#L107) | Jugador o equipo. | Implementado y verificado | Price, ingest_prices y quotes_at. Validación, historial y retirada comprobados con datos de prueba. |
| [05.11](../SPECIFICATION.md#L108) | Familia estadística. | Implementado y verificado | Price, ingest_prices y quotes_at. Validación, historial y retirada comprobados con datos de prueba. |
| [05.12](../SPECIFICATION.md#L109) | Línea. | Implementado y verificado | Price, ingest_prices y quotes_at. Validación, historial y retirada comprobados con datos de prueba. |
| [05.13](../SPECIFICATION.md#L110) | Cuota decimal. | Implementado y verificado | Price, ingest_prices y quotes_at. Validación, historial y retirada comprobados con datos de prueba. |
| [05.14](../SPECIFICATION.md#L111) | Fuente. | Implementado y verificado | Price, ingest_prices y quotes_at. Validación, historial y retirada comprobados con datos de prueba. |
| [05.15](../SPECIFICATION.md#L112) | Hora de captura. | Implementado y verificado | Price, ingest_prices y quotes_at. Validación, historial y retirada comprobados con datos de prueba. |
| [05.16](../SPECIFICATION.md#L113) | Estado de disponibilidad. | Implementado y verificado | Price, ingest_prices y quotes_at. Validación, historial y retirada comprobados con datos de prueba. |
| [05.17](../SPECIFICATION.md#L114) | Historial de modificaciones. | Implementado y verificado | Price, ingest_prices y quotes_at. Validación, historial y retirada comprobados con datos de prueba. |
| [05.18](../SPECIFICATION.md#L115) | Correspondencia inequívoca entre jugadores y eventos. | Parcial | IDs y última afiliación observada. No acredita presencia en la plantilla actual. |
| [05.19](../SPECIFICATION.md#L117) | Nunca presentar cuotas de otras fuentes como si fueran de Betano. | Implementado y verificado | Proveedor explícito sin asignaciones por defecto ni sustitución automática. Confianza declarativa. |
| [05.20](../SPECIFICATION.md#L119) | Si la adquisición automatizada no es viable, documentar el bloqueo y mantener un mecanismo de importación autorizado. | Implementado y verificado | docs/FUENTES.md y docs/precios.csv. Carga local para registros con respaldo. |

## 6. Base de datos histórica

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [06.01](../SPECIFICATION.md#L125) | Jugadores y equipos. | Implementado y verificado | persistence/v1.py, store.save y revisión SQL de eventos, entidades y hechos observados. |
| [06.02](../SPECIFICATION.md#L126) | Partidos. | Implementado y verificado | persistence/v1.py, store.save y revisión SQL de eventos, entidades y hechos observados. |
| [06.03](../SPECIFICATION.md#L127) | Temporadas. | Implementado y verificado | persistence/v1.py, store.save y revisión SQL de eventos, entidades y hechos observados. |
| [06.04](../SPECIFICATION.md#L128) | Estadísticas individuales y colectivas. | Implementado y verificado | persistence/v1.py, store.save y revisión SQL de eventos, entidades y hechos observados. |
| [06.05](../SPECIFICATION.md#L129) | Lesiones. | Implementado y verificado | persistence/v1.py, store.save y revisión SQL de eventos, entidades y hechos observados. |
| [06.06](../SPECIFICATION.md#L130) | Rotaciones. | Parcial | Box scores y contexto en documentos, sin secuencia de sustituciones ni noticias. |
| [06.07](../SPECIFICATION.md#L131) | Contexto deportivo. | Parcial | Box scores y contexto en documentos, sin secuencia de sustituciones ni noticias. |
| [06.08](../SPECIFICATION.md#L132) | Snapshots de precios. | Implementado y verificado | prices con clave única e historia, test_csv_price_history_and_conflict. |
| [06.09](../SPECIFICATION.md#L133) | Predicciones prepartido. | Implementado y verificado | predictions y models con versión, semilla y configuración. Prueba de inmutabilidad. |
| [06.10](../SPECIFICATION.md#L134) | Versiones de modelos. | Implementado y verificado | predictions y models con versión, semilla y configuración. Prueba de inmutabilidad. |
| [06.11](../SPECIFICATION.md#L135) | Resultados reales. | Implementado y verificado | Finales observados y test_end_to_end con resolución sintética posterior. |
| [06.12](../SPECIFICATION.md#L136) | Métricas de evaluación. | Implementado y verificado | evaluations, audits, incidents y experiments. Persistencia comprobada en pruebas y lote. |
| [06.13](../SPECIFICATION.md#L137) | Auditorías. | Implementado y verificado | evaluations, audits, incidents y experiments. Persistencia comprobada en pruebas y lote. |
| [06.14](../SPECIFICATION.md#L138) | Incidencias. | Implementado y verificado | evaluations, audits, incidents y experiments. Persistencia comprobada en pruebas y lote. |
| [06.15](../SPECIFICATION.md#L139) | Experimentos. | Implementado y verificado | evaluations, audits, incidents y experiments. Persistencia comprobada en pruebas y lote. |
| [06.16](../SPECIFICATION.md#L141) | Implementar identificadores estables, migraciones, deduplicación, idempotencia y almacenamiento temporal consistente. | Implementado y verificado | Migraciones y repetición en SQLite y PostgreSQL. Las copias antiguas se preservan y deduplican al leer. |
| [06.17](../SPECIFICATION.md#L143) | Utilizar UTC internamente y America/Santiago para presentación. | Implementado y verificado | stamp, local y test_clock_and_dst. Día deportivo por reloj del proveedor. |

## 7. Feature engineering NBA

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [07.01](../SPECIFICATION.md#L147) | Incorporar ventanas de últimos 5, 10 y 20 partidos, temporada completa y ventanas ponderadas temporalmente. | Parcial | Ventanas 5, 10, 20, ponderación y temporada observada. Temporada incompleta. |
| [07.02](../SPECIFICATION.md#L151) | Media, mediana, desviación estándar, cuantiles y dispersión. | Implementado y verificado | features.describe, windows y player_context con n y desviación muestral. |
| [07.03](../SPECIFICATION.md#L152) | Minutos y estabilidad de minutos. | Implementado y verificado | features.describe, windows y player_context con n y desviación muestral. |
| [07.04](../SPECIFICATION.md#L153) | Frecuencia histórica exacta con numerador y denominador. | Implementado y verificado | test_counts_and_windows y test_end_to_end conservan numerador y denominador. |
| [07.05](../SPECIFICATION.md#L154) | FGA, 3PA y FTA. | Implementado y verificado | Líneas individuales con tiros y cocientes de sumas. Denominador cero produce dato ausente. |
| [07.06](../SPECIFICATION.md#L155) | Eficiencia de lanzamiento. | Implementado y verificado | Líneas individuales con tiros y cocientes de sumas. Denominador cero produce dato ausente. |
| [07.07](../SPECIFICATION.md#L156) | Usage rate. | Parcial | Uso estimado por minutos y finalizaciones. No hay medición de posesiones individuales. |
| [07.08](../SPECIFICATION.md#L157) | Oportunidades de rebote. | Pendiente | Falta tracking de oportunidades y pases potenciales. |
| [07.09](../SPECIFICATION.md#L158) | Asistencias potenciales. | Pendiente | Falta tracking de oportunidades y pases potenciales. |
| [07.10](../SPECIFICATION.md#L159) | Posesiones y pace. | Parcial | Aproximaciones con FGA, FTA, OREB, TO y minutos. No hay referencia oficial conciliada. |
| [07.11](../SPECIFICATION.md#L160) | Offensive y defensive rating. | Parcial | Aproximaciones con FGA, FTA, OREB, TO y minutos. No hay referencia oficial conciliada. |
| [07.12](../SPECIFICATION.md#L161) | Rendimiento local y visitante. | Parcial | División local y visita por equipo. Falta separación individual completa. |
| [07.13](../SPECIFICATION.md#L162) | Descanso y fatiga. | Parcial | Descanso y B2B. Sin modelo de fatiga ni desplazamiento. |
| [07.14](../SPECIFICATION.md#L163) | Riesgo de blowout. | Parcial | Frecuencia de márgenes absolutos de 20 o más y de cinco faltas. No son riesgos predictivos. |
| [07.15](../SPECIFICATION.md#L164) | Riesgo de faltas. | Parcial | Frecuencia de márgenes absolutos de 20 o más y de cinco faltas. No son riesgos predictivos. |
| [07.16](../SPECIFICATION.md#L165) | Cambios de titularidad y rol. | Parcial | Seis transiciones recientes de titularidad. Rol y minutos insuficientes en gran parte de la muestra. |
| [07.17](../SPECIFICATION.md#L166) | Rendimiento con y sin compañeros clave. | Parcial | Partidos conjuntos para dos pares. Sin comparador de ausencia ni minutos simultáneos. |
| [07.18](../SPECIFICATION.md#L167) | Disponibilidad de defensores relevantes. | Pendiente | Sin asignaciones defensivas ni contexto táctico estructurado. |
| [07.19](../SPECIFICATION.md#L168) | Matchup y contexto táctico. | Pendiente | Sin asignaciones defensivas ni contexto táctico estructurado. |
| [07.20](../SPECIFICATION.md#L170) | Separar volumen de oportunidades de efectividad. | Implementado y verificado | Intentos y conversiones separados en features.player_context. |
| [07.21](../SPECIFICATION.md#L172) | Distinguir partidos compartidos de minutos y posesiones realmente compartidos. | Parcial | Se identifican partidos conjuntos. Sin posesiones ni minutos simultáneos verificados. |
| [07.22](../SPECIFICATION.md#L174) | No atribuir causalidad a correlaciones observacionales sin evidencia. | Implementado y verificado | Interpretación descriptiva y advertencia en el dashboard y la arquitectura. |
| [07.23](../SPECIFICATION.md#L176) | Regularizar muestras pequeñas y evitar extrapolar enfrentamientos de contextos deportivos incompatibles. | Parcial | Masa previa, mínimos y misma fase. Faltan filtros de contexto táctico y cambios de entrenador. |

## 8. Cobertura exhaustiva

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [08.01](../SPECIFICATION.md#L180) | Construir una matriz de cobertura por partido, equipo, jugador de rotación y familia estadística. | Parcial | Se cubren entidades observadas y las exclusivas de partes. Sin prueba de plantilla exhaustiva. |
| [08.02](../SPECIFICATION.md#L184) | Puntos. | Implementado y verificado | PLAYER, features.values y coverage.matrix. Doce familias por entidad, incluidas PR, PA, RA, PRA, DD y TD. |
| [08.03](../SPECIFICATION.md#L185) | Rebotes. | Implementado y verificado | PLAYER, features.values y coverage.matrix. Doce familias por entidad, incluidas PR, PA, RA, PRA, DD y TD. |
| [08.04](../SPECIFICATION.md#L186) | Asistencias. | Implementado y verificado | PLAYER, features.values y coverage.matrix. Doce familias por entidad, incluidas PR, PA, RA, PRA, DD y TD. |
| [08.05](../SPECIFICATION.md#L187) | Triples. | Implementado y verificado | PLAYER, features.values y coverage.matrix. Doce familias por entidad, incluidas PR, PA, RA, PRA, DD y TD. |
| [08.06](../SPECIFICATION.md#L188) | Robos. | Implementado y verificado | PLAYER, features.values y coverage.matrix. Doce familias por entidad, incluidas PR, PA, RA, PRA, DD y TD. |
| [08.07](../SPECIFICATION.md#L189) | Bloqueos. | Implementado y verificado | PLAYER, features.values y coverage.matrix. Doce familias por entidad, incluidas PR, PA, RA, PRA, DD y TD. |
| [08.08](../SPECIFICATION.md#L190) | Puntos + rebotes. | Implementado y verificado | PLAYER, features.values y coverage.matrix. Doce familias por entidad, incluidas PR, PA, RA, PRA, DD y TD. |
| [08.09](../SPECIFICATION.md#L191) | Puntos + asistencias. | Implementado y verificado | PLAYER, features.values y coverage.matrix. Doce familias por entidad, incluidas PR, PA, RA, PRA, DD y TD. |
| [08.10](../SPECIFICATION.md#L192) | Rebotes + asistencias. | Implementado y verificado | PLAYER, features.values y coverage.matrix. Doce familias por entidad, incluidas PR, PA, RA, PRA, DD y TD. |
| [08.11](../SPECIFICATION.md#L193) | Puntos + rebotes + asistencias. | Implementado y verificado | PLAYER, features.values y coverage.matrix. Doce familias por entidad, incluidas PR, PA, RA, PRA, DD y TD. |
| [08.12](../SPECIFICATION.md#L194) | Dobles y triples dobles cuando corresponda. | Implementado y verificado | PLAYER, features.values y coverage.matrix. Doce familias por entidad, incluidas PR, PA, RA, PRA, DD y TD. |
| [08.13](../SPECIFICATION.md#L195) | Totales y resultados colectivos. | Implementado y verificado | Un TOTAL de partido y dos filas por equipo para TEAM_PTS y WIN. Sin precio real. |
| [08.14](../SPECIFICATION.md#L196) | Segmentos temporales cuando existan datos suficientes. | Pendiente | Se validan parciales de marcador, pero faltan mercados por segmento. |
| [08.15](../SPECIFICATION.md#L198) | Distinguir cada mercado como revisado, pendiente, sin datos, sin precio confirmado, no disponible o excluido con motivo. | Implementado y verificado | Seis estados en coverage.matrix. Las bajas incluyen motivo y los importes faltantes no se imputan. |
| [08.16](../SPECIFICATION.md#L200) | Conservar un inventario histórico de jugadores y familias recurrentes para detectar omisiones. | Parcial | Informes e inventario derivado de boxes e injuries. Sin catálogo externo completo. |
| [08.17](../SPECIFICATION.md#L202) | No limitarse a estrellas ni olvidar jugadores secundarios beneficiados por cambios de rotación. | Parcial | Se recorren todos los IDs observados. No hay estimador del beneficio por cambio de rotación. |
| [08.18](../SPECIFICATION.md#L204) | Evaluar líneas alternativas de forma sistemática y comprobar la monotonía de las probabilidades entre umbrales anidados. | Implementado y verificado | compare y audit procesan umbrales alternativos. Monotonía ejercitada con pruebas sintéticas. |

## 9. Motor probabilístico

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [09.01](../SPECIFICATION.md#L208) | Implementar primero baselines estadísticos reproducibles. | Implementado y verificado | Distribución empírica de pares y referencia beta reproducibles en models.py. |
| [09.02](../SPECIFICATION.md#L212) | Distribuciones empíricas. | Implementado y verificado | Distribución empírica de pares y referencia beta reproducibles en models.py. |
| [09.03](../SPECIFICATION.md#L213) | Poisson. | Implementado y verificado | Ensayo marginal de puntos por equipo sobre 92 observaciones reconstruidas, sin uso operativo. |
| [09.04](../SPECIFICATION.md#L214) | Binomial negativa. | Implementado y verificado | Ensayo marginal de puntos por equipo sobre 92 observaciones reconstruidas, sin uso operativo. |
| [09.05](../SPECIFICATION.md#L215) | Modelos jerárquicos cuando exista evidencia suficiente. | Pendiente | Sin ajuste jerárquico, regresión, boosting o generador de minutos y volumen. |
| [09.06](../SPECIFICATION.md#L216) | Regresiones regularizadas. | Pendiente | Sin ajuste jerárquico, regresión, boosting o generador de minutos y volumen. |
| [09.07](../SPECIFICATION.md#L217) | Gradient boosting. | Pendiente | Sin ajuste jerárquico, regresión, boosting o generador de minutos y volumen. |
| [09.08](../SPECIFICATION.md#L218) | Modelos de minutos y volumen. | Pendiente | Sin ajuste jerárquico, regresión, boosting o generador de minutos y volumen. |
| [09.09](../SPECIFICATION.md#L219) | Modelos de distribución y cuantiles. | Parcial | Cuantiles empíricos del margen. Sin regresión de cuantiles entrenada. |
| [09.10](../SPECIFICATION.md#L221) | Comparar modelos mediante validación temporal fuera de muestra. | Implementado y verificado | Quince comparaciones reales con cortes previos y dos referencias. Una sola jornada, sin validar generalización. |
| [09.11](../SPECIFICATION.md#L223) | Estimar incertidumbre y sensibilidad a cambios de minutos, uso, volumen y disponibilidad. | Parcial | Intervalos empíricos y error de simulación. Faltan escenarios causales y sensibilidad estructural. |
| [09.12](../SPECIFICATION.md#L225) | No presentar probabilidades excesivamente precisas cuando la calidad de datos no lo permita. | Implementado y verificado | Porcentajes redondeados en informes y advertencia del carácter experimental. |
| [09.13](../SPECIFICATION.md#L227) | Aplicar calibración probabilística únicamente sobre conjuntos de validación apropiados. | Pendiente | No se ajusta calibrador. Faltan ventanas independientes suficientes. |

## 10. Simulación Monte Carlo

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [10.01](../SPECIFICATION.md#L231) | Implementar simulaciones reproducibles con semillas configurables. | Implementado y verificado | Simulación repetida, semilla 12345 y 10.000 extracciones por encuentro. |
| [10.02](../SPECIFICATION.md#L235) | Minutos. | Parcial | Minutos individuales por partido guardados en filas conjuntas. Sin tiempo de cancha simultáneo. |
| [10.03](../SPECIFICATION.md#L236) | Posesiones. | Pendiente | No se simulan posesiones conjuntas. |
| [10.04](../SPECIFICATION.md#L237) | Volumen ofensivo. | Parcial | joint_players preserva la fila de compañeros con minutos, tiros, producción, rebotes y asistencias. Dos pares con histórico común. |
| [10.05](../SPECIFICATION.md#L238) | Eficiencia. | Parcial | joint_players preserva la fila de compañeros con minutos, tiros, producción, rebotes y asistencias. Dos pares con histórico común. |
| [10.06](../SPECIFICATION.md#L239) | Rebotes. | Parcial | joint_players preserva la fila de compañeros con minutos, tiros, producción, rebotes y asistencias. Dos pares con histórico común. |
| [10.07](../SPECIFICATION.md#L240) | Asistencias. | Parcial | joint_players preserva la fila de compañeros con minutos, tiros, producción, rebotes y asistencias. Dos pares con histórico común. |
| [10.08](../SPECIFICATION.md#L241) | Producción conjunta de compañeros. | Parcial | joint_players preserva la fila de compañeros con minutos, tiros, producción, rebotes y asistencias. Dos pares con histórico común. |
| [10.09](../SPECIFICATION.md#L242) | Escenarios de lesiones y rotaciones. | Pendiente | Falta generador de escenarios de lesión y rotación. |
| [10.10](../SPECIFICATION.md#L244) | No asumir independencia entre variables del mismo partido. | Implementado y verificado | Remuestreo pareado y probabilidad conjunta directa. test_joint_reproducible. |
| [10.11](../SPECIFICATION.md#L246) | Documentar supuestos, sensibilidad, estabilidad numérica y limitaciones. | Parcial | Documentación, control de suma y contraste de error Monte Carlo. Sensibilidad incompleta. |
| [10.12](../SPECIFICATION.md#L248) | Comparar resultados simulados con distribuciones reales fuera de muestra. | Parcial | Brier simulado 0,24143 sobre 15 originales resueltos. Falta evaluación prospectiva de la distribución completa. |

## 11. Evaluación cuantitativa de mercados

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [11.01](../SPECIFICATION.md#L254) | Calcular probabilidades implícitas de precios verificados. | Implementado y verificado | Funciones de compare, overround, precio normalizado y brecha condicional ensayadas con fixtures de precio. Sin comparación real. |
| [11.02](../SPECIFICATION.md#L255) | Distinguir probabilidades históricas de predictivas. | Implementado y verificado | Funciones de compare, overround, precio normalizado y brecha condicional ensayadas con fixtures de precio. Sin comparación real. |
| [11.03](../SPECIFICATION.md#L256) | Estudiar márgenes de mercado cuando existan precios comparables de ambos lados. | Implementado y verificado | Funciones de compare, overround, precio normalizado y brecha condicional ensayadas con fixtures de precio. Sin comparación real. |
| [11.04](../SPECIFICATION.md#L257) | Evaluar diferencias entre probabilidades del modelo y referencias observadas. | Implementado y verificado | Funciones de compare, overround, precio normalizado y brecha condicional ensayadas con fixtures de precio. Sin comparación real. |
| [11.05](../SPECIFICATION.md#L258) | Analizar incertidumbre y errores de calibración. | Parcial | ECE descriptivo y bandas del margen, sin calibración prospectiva. |
| [11.06](../SPECIFICATION.md#L259) | Estudiar movimientos de líneas y precios de cierre. | Parcial | Cambios y comparación con última observación. Sin precio de cierre certificado. |
| [11.07](../SPECIFICATION.md#L260) | Evaluar dependencias estadísticas entre condiciones. | Parcial | Dos pares y condición de victoria con total alto. Sin dependencia multimercado general. |
| [11.08](../SPECIFICATION.md#L261) | Evitar multiplicar probabilidades marginales cuando las variables sean dependientes. | Implementado y verificado | Estimación conjunta por filas y no por producto. Ver models.py. |
| [11.09](../SPECIFICATION.md#L263) | No afirmar valor económico positivo ni rentabilidad sin evidencia suficiente. | Implementado y verificado | Inspección de interfaz, informes y CLI. Sin ejecución, montos recomendados ni promesas de rentabilidad. |
| [11.10](../SPECIFICATION.md#L265) | No recomendar montos, ejecutar apuestas ni generar decisiones monetarias automáticas. | Implementado y verificado | Inspección de interfaz, informes y CLI. Sin ejecución, montos recomendados ni promesas de rentabilidad. |

## 12. Arquitectura de agentes

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [12.01](../SPECIFICATION.md#L269) | Implementar responsabilidades separadas y contratos estructurados entre componentes. | Parcial | Contratos Pydantic en frontera. Entre agentes también circulan diccionarios sin tipado completo. |
| [12.02](../SPECIFICATION.md#L273) | Coordina ejecuciones, dependencias, errores y estado de cobertura. | Implementado y verificado | Supervisor y DataCollector probados con fallos, migraciones, recibos y repetición. |
| [12.03](../SPECIFICATION.md#L277) | Obtiene, valida y almacena datos. | Implementado y verificado | Supervisor y DataCollector probados con fallos, migraciones, recibos y repetición. |
| [12.04](../SPECIFICATION.md#L281) | Procesa lesiones, noticias, cambios de rol y contexto deportivo. | Parcial | Lesiones e historial de rol. Sin noticias ni cambios tácticos. |
| [12.05](../SPECIFICATION.md#L285) | Ejecuta los modelos estadísticos y simulaciones. | Implementado y verificado | QuantAnalyst ejecuta el modelo y el remuestreo. |
| [12.06](../SPECIFICATION.md#L289) | Recalcula resultados, detecta contradicciones, cuestiona supuestos, busca omisiones y verifica fuentes. | Parcial | Segundo cálculo escalar independiente y control de omisiones. Sin segunda fuente estadística integral. |
| [12.07](../SPECIFICATION.md#L293) | Evalúa predicciones anteriores y detecta degradación. | Implementado y verificado | settle resolvió 15 eventos reales. drift probado con datos sintéticos, sin muestra real suficiente. |
| [12.08](../SPECIFICATION.md#L297) | Identifica problemas técnicos, genera incidencias y propone mejoras mediante cambios versionados. | Parcial | Incidencias y propuesta genérica. Los parches versionados son del trabajo de auditoría. |
| [12.09](../SPECIFICATION.md#L299) | Implementar inicialmente estos agentes como componentes Python con responsabilidades deterministas. Incorporar modelos de lenguaje únicamente cuando aporten una ventaja verificable. | Implementado y verificado | Componentes Python con semillas y sin agente generativo en ejecución. |
| [12.10](../SPECIFICATION.md#L301) | No permitir modificaciones autónomas directas en producción sin pruebas y aprobación. | Implementado y verificado | Sin escritor de código ni mecanismo de despliegue en el ciclo. |

## 13. Backtesting y aprendizaje

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [13.01](../SPECIFICATION.md#L307) | Walk-forward validation. | Implementado y verificado | Quince casos reales y tres sintéticos. El corte de lectura es idéntico byte por byte antes y después de los finales. |
| [13.02](../SPECIFICATION.md#L308) | Separación temporal estricta. | Implementado y verificado | Quince casos reales y tres sintéticos. El corte de lectura es idéntico byte por byte antes y después de los finales. |
| [13.03](../SPECIFICATION.md#L309) | Prevención de data leakage. | Implementado y verificado | Quince casos reales y tres sintéticos. El corte de lectura es idéntico byte por byte antes y después de los finales. |
| [13.04](../SPECIFICATION.md#L310) | Comparación de baselines. | Implementado y verificado | evaluation.metrics con Brier, log loss, curvas, ECE, MAE, MSE y cobertura. Reconstrucción diferenciada. |
| [13.05](../SPECIFICATION.md#L311) | Brier Score. | Implementado y verificado | evaluation.metrics con Brier, log loss, curvas, ECE, MAE, MSE y cobertura. Reconstrucción diferenciada. |
| [13.06](../SPECIFICATION.md#L312) | Log Loss. | Implementado y verificado | evaluation.metrics con Brier, log loss, curvas, ECE, MAE, MSE y cobertura. Reconstrucción diferenciada. |
| [13.07](../SPECIFICATION.md#L313) | Curvas de calibración. | Implementado y verificado | evaluation.metrics con Brier, log loss, curvas, ECE, MAE, MSE y cobertura. Reconstrucción diferenciada. |
| [13.08](../SPECIFICATION.md#L314) | Error absoluto y cuadrático. | Implementado y verificado | evaluation.metrics con Brier, log loss, curvas, ECE, MAE, MSE y cobertura. Reconstrucción diferenciada. |
| [13.09](../SPECIFICATION.md#L315) | Cobertura de intervalos predictivos. | Implementado y verificado | evaluation.metrics con Brier, log loss, curvas, ECE, MAE, MSE y cobertura. Reconstrucción diferenciada. |
| [13.10](../SPECIFICATION.md#L316) | Evaluación por jugador, equipo, familia estadística y contexto. | Parcial | Agrupaciones por equipo, jugador, familia y proveedor. Faltan estratos de contexto y muestra real cotizada. |
| [13.11](../SPECIFICATION.md#L317) | Retorno hipotético de unidad fija exclusivamente para investigación histórica. | Implementado y verificado | test_end_to_end. Retorno fijo hipotético solo tras final observado. |
| [13.12](../SPECIFICATION.md#L318) | Comparación con referencias de cierre cuando estén disponibles. | Parcial | Último precio observado en la línea. Cierre oficial no demostrado. |
| [13.13](../SPECIFICATION.md#L320) | Guardar las predicciones originales de manera inmutable. | Implementado y verificado | Triggers, orden canónico, no escritura retroactiva en review. Pruebas de actualización, reemplazo y borrado. |
| [13.14](../SPECIFICATION.md#L322) | No modificar retrospectivamente probabilidades para mejorar resultados históricos. | Implementado y verificado | Triggers, orden canónico, no escritura retroactiva en review. Pruebas de actualización, reemplazo y borrado. |
| [13.15](../SPECIFICATION.md#L324) | Detectar drift y cambios de rendimiento. | Implementado y verificado | Regla descriptiva de 30 contra 30 y umbral 0,05 probada con fixtures. |
| [13.16](../SPECIFICATION.md#L326) | No promover nuevos modelos sin superar criterios de aceptación predefinidos. | Parcial | Sin promoción automática. Criterios en ROADMAP aún no son una puerta programática completa. |

## 14. Dashboard

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [14.01](../SPECIFICATION.md#L332) | Estado de adquisición de datos. | Implementado y verificado | dashboard.py, AppTest y Chromium con informe real. Series por equipo y filtros en cobertura. |
| [14.02](../SPECIFICATION.md#L333) | Cobertura por jornada y partido. | Implementado y verificado | dashboard.py, AppTest y Chromium con informe real. Series por equipo y filtros en cobertura. |
| [14.03](../SPECIFICATION.md#L334) | Filtros por jugador, equipo y mercado. | Implementado y verificado | dashboard.py, AppTest y Chromium con informe real. Series por equipo y filtros en cobertura. |
| [14.04](../SPECIFICATION.md#L335) | Gráficos de últimos 5, 10 y 20 partidos. | Implementado y verificado | dashboard.py, AppTest y Chromium con informe real. Series por equipo y filtros en cobertura. |
| [14.05](../SPECIFICATION.md#L336) | Distribuciones estadísticas. | Implementado y verificado | dashboard.py, AppTest y Chromium con informe real. Series por equipo y filtros en cobertura. |
| [14.06](../SPECIFICATION.md#L337) | Líneas observadas. | Parcial | Vista de líneas con carga sintética. Sin precio real de referencia. |
| [14.07](../SPECIFICATION.md#L338) | Intervalos predictivos. | Implementado y verificado | Intervalos del margen y parte de ESPN con ausencia explícita. |
| [14.08](../SPECIFICATION.md#L339) | Contexto de lesiones. | Implementado y verificado | Intervalos del margen y parte de ESPN con ausencia explícita. |
| [14.09](../SPECIFICATION.md#L340) | Cambios históricos de precios. | Parcial | Historial de importaciones probado en AppTest. Sin serie real. |
| [14.10](../SPECIFICATION.md#L341) | Resultados de simulaciones. | Implementado y verificado | Panel, gráficos y comparaciones con navegación local. La curva se muestra si la muestra no está vacía. |
| [14.11](../SPECIFICATION.md#L342) | Métricas de calibración. | Implementado y verificado | Panel, gráficos y comparaciones con navegación local. La curva se muestra si la muestra no está vacía. |
| [14.12](../SPECIFICATION.md#L343) | Histórico de predicciones. | Implementado y verificado | Panel, gráficos y comparaciones con navegación local. La curva se muestra si la muestra no está vacía. |
| [14.13](../SPECIFICATION.md#L344) | Comparación de modelos. | Implementado y verificado | Panel, gráficos y comparaciones con navegación local. La curva se muestra si la muestra no está vacía. |
| [14.14](../SPECIFICATION.md#L345) | Incidencias y auditorías. | Implementado y verificado | Panel, gráficos y comparaciones con navegación local. La curva se muestra si la muestra no está vacía. |
| [14.15](../SPECIFICATION.md#L346) | Estado de servicios. | Parcial | Estado de ejecuciones y base. Sin monitor externo de runners ni disponibilidad continua. |
| [14.16](../SPECIFICATION.md#L348) | Diferenciar visualmente datos observados, estimados y faltantes. | Implementado y verificado | Insignias de observado y estimación, avisos y abstenciones. |

## 15. Automatización operativa

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [15.01](../SPECIFICATION.md#L352) | Diseñar ejecución independiente del computador del usuario. | Parcial | CI y PostgreSQL efímero operativos en GitHub. Faltan calendario activo y almacenamiento remoto persistente. |
| [15.02](../SPECIFICATION.md#L354) | Considerar inicialmente GitHub Actions para procesos periódicos y posteriormente un servicio cloud si la duración, frecuencia o persistencia lo requieren. | Parcial | CI y PostgreSQL efímero operativos en GitHub. Faltan calendario activo y almacenamiento remoto persistente. |
| [15.03](../SPECIFICATION.md#L358) | 08:00: evaluación de resultados anteriores. | Parcial | Funciones de turno configurables en Santiago. Se ensayó el planificador local, sin comprobar puntualidad en Actions. |
| [15.04](../SPECIFICATION.md#L359) | 09:00: adquisición inicial. | Parcial | Funciones de turno configurables en Santiago. Se ensayó el planificador local, sin comprobar puntualidad en Actions. |
| [15.05](../SPECIFICATION.md#L360) | 12:00: actualización de datos. | Parcial | Funciones de turno configurables en Santiago. Se ensayó el planificador local, sin comprobar puntualidad en Actions. |
| [15.06](../SPECIFICATION.md#L361) | 15:00: ejecución de modelos. | Parcial | Funciones de turno configurables en Santiago. Se ensayó el planificador local, sin comprobar puntualidad en Actions. |
| [15.07](../SPECIFICATION.md#L362) | 17:00: informe principal. | Parcial | Funciones de turno configurables en Santiago. Se ensayó el planificador local, sin comprobar puntualidad en Actions. |
| [15.08](../SPECIFICATION.md#L363) | Antes de partidos: revalidación de disponibilidad cuando la infraestructura lo permita. | Parcial | Ventanas pre y post y tarea dominical. Sin evidencia de ejecución remota. |
| [15.09](../SPECIFICATION.md#L364) | Después de partidos: actualización de resultados. | Parcial | Ventanas pre y post y tarea dominical. Sin evidencia de ejecución remota. |
| [15.10](../SPECIFICATION.md#L365) | Semanalmente: revisión de desempeño. | Parcial | Ventanas pre y post y tarea dominical. Sin evidencia de ejecución remota. |
| [15.11](../SPECIFICATION.md#L367) | Los horarios deben ser configurables. | Implementado y verificado | Config.steps y validación HH:MM con pruebas de zona. |
| [15.12](../SPECIFICATION.md#L369) | Contemplar retrasos, fallos de red, ejecuciones concurrentes, idempotencia y recuperación. | Parcial | Exclusión, reintento e idempotencia. Recuperación de varios días y cortes de servicio sin certificar. |
| [15.13](../SPECIFICATION.md#L371) | No duplicar ni modificar automatizaciones externas existentes sin autorización. | Implementado y verificado | No se crearon automatizaciones auxiliares ni se activó producción. |

## 16. Seguridad

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [16.01](../SPECIFICATION.md#L375) | No almacenar credenciales en código. | Implementado y verificado | Inspección de Git y prueba de censura de errores. Solo remoto origin en el trabajo del proyecto. |
| [16.02](../SPECIFICATION.md#L376) | No registrar secretos. | Implementado y verificado | Inspección de Git y prueba de censura de errores. Solo remoto origin en el trabajo del proyecto. |
| [16.03](../SPECIFICATION.md#L377) | No acceder a otros repositorios. | Implementado y verificado | Inspección de Git y prueba de censura de errores. Solo remoto origin en el trabajo del proyecto. |
| [16.04](../SPECIFICATION.md#L378) | Utilizar permisos mínimos. | Parcial | contents read y secretos acotados al paso de lote. Falta comprobar permisos de la cuenta PostgreSQL de producción. |
| [16.05](../SPECIFICATION.md#L379) | Validar entradas externas. | Implementado y verificado | Validación de entradas y lectura inerte de JSON y HTML. Sin evaluación de instrucciones de proveedores. |
| [16.06](../SPECIFICATION.md#L380) | Tratar contenido de páginas web y noticias como datos no confiables. | Implementado y verificado | Validación de entradas y lectura inerte de JSON y HTML. Sin evaluación de instrucciones de proveedores. |
| [16.07](../SPECIFICATION.md#L381) | Prevenir prompt injection. | Implementado y verificado | Validación de entradas y lectura inerte de JSON y HTML. Sin evaluación de instrucciones de proveedores. |
| [16.08](../SPECIFICATION.md#L382) | Mantener aislamiento entre pruebas y producción. | Implementado y verificado | Directorios temporales, copia separada de auditoría y PostgreSQL efímero aislado. |
| [16.09](../SPECIFICATION.md#L383) | Documentar dependencias y licencias. | Implementado y verificado | docs/DEPENDENCIAS.md y uv.lock. |
| [16.10](../SPECIFICATION.md#L384) | No publicar información privada. | Implementado y verificado | Rama sin datos locales ni direcciones personales nuevas. Metadatos heredados de main sin alterar. |
| [16.11](../SPECIFICATION.md#L385) | No ejecutar operaciones monetarias. | Implementado y verificado | Revisión de rutas, GET y componentes de investigación. |

## 17. Extensión futura a fútbol

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [17.01](../SPECIFICATION.md#L391) | Calendario y alineaciones. | Parcial | Arquitectura futura y reutilización de infraestructura. Faltan contratos deportivos de fútbol. |
| [17.02](../SPECIFICATION.md#L392) | Titulares y suplentes. | Parcial | Arquitectura futura y reutilización de infraestructura. Faltan contratos deportivos de fútbol. |
| [17.03](../SPECIFICATION.md#L393) | Lesiones y contexto competitivo. | Parcial | Arquitectura futura y reutilización de infraestructura. Faltan contratos deportivos de fútbol. |
| [17.04](../SPECIFICATION.md#L394) | Goles y goles esperados. | Pendiente | Sin adaptador, familias ni modelos específicos de fútbol. |
| [17.05](../SPECIFICATION.md#L395) | Remates y remates a puerta. | Pendiente | Sin adaptador, familias ni modelos específicos de fútbol. |
| [17.06](../SPECIFICATION.md#L396) | Córners. | Pendiente | Sin adaptador, familias ni modelos específicos de fútbol. |
| [17.07](../SPECIFICATION.md#L397) | Atajadas. | Pendiente | Sin adaptador, familias ni modelos específicos de fútbol. |
| [17.08](../SPECIFICATION.md#L398) | Faltas y tarjetas. | Pendiente | Sin adaptador, familias ni modelos específicos de fútbol. |
| [17.09](../SPECIFICATION.md#L399) | Árbitros. | Pendiente | Sin adaptador, familias ni modelos específicos de fútbol. |
| [17.10](../SPECIFICATION.md#L400) | Segmentos de primer y segundo tiempo. | Pendiente | Sin adaptador, familias ni modelos específicos de fútbol. |
| [17.11](../SPECIFICATION.md#L401) | Rotaciones de copa. | Pendiente | Sin adaptador, familias ni modelos específicos de fútbol. |
| [17.12](../SPECIFICATION.md#L402) | Localía. | Pendiente | Sin adaptador, familias ni modelos específicos de fútbol. |
| [17.13](../SPECIFICATION.md#L403) | Estilos tácticos. | Pendiente | Sin adaptador, familias ni modelos específicos de fútbol. |
| [17.14](../SPECIFICATION.md#L404) | Históricos de precios autorizados. | Parcial | Registro de precios reutilizable a nivel de concepto. Catálogo actual NBA. |
| [17.15](../SPECIFICATION.md#L406) | Mantener modelos específicos para cada deporte y compartir únicamente infraestructura compatible. | Parcial | Separación documentada. Tipos Game y Player actuales aún incluyen reglas NBA. |
| [17.16](../SPECIFICATION.md#L408) | No implementar modelos de fútbol extrapolando directamente los de NBA. | Implementado y verificado | Auditoría de código. No hay modelo NBA aplicado a fútbol. |

## 18. Pruebas y criterios de aceptación

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [18.01](../SPECIFICATION.md#L412) | Implementar pruebas unitarias, integración y end-to-end. | Implementado y verificado | Pruebas unitarias, integración, ejecución completa, identidades y zonas en tests/. |
| [18.02](../SPECIFICATION.md#L416) | Identificación correcta de eventos y jugadores. | Implementado y verificado | Pruebas unitarias, integración, ejecución completa, identidades y zonas en tests/. |
| [18.03](../SPECIFICATION.md#L417) | Integridad de datos. | Implementado y verificado | Pruebas unitarias, integración, ejecución completa, identidades y zonas en tests/. |
| [18.04](../SPECIFICATION.md#L418) | Timestamps y zonas horarias. | Implementado y verificado | Pruebas unitarias, integración, ejecución completa, identidades y zonas en tests/. |
| [18.05](../SPECIFICATION.md#L419) | Ausencia de data leakage. | Implementado y verificado | tests/test_audit.py y test_research.py. Futuros excluidos, conteos, monotonía y recálculo. |
| [18.06](../SPECIFICATION.md#L420) | Conteos históricos exactos. | Implementado y verificado | tests/test_audit.py y test_research.py. Futuros excluidos, conteos, monotonía y recálculo. |
| [18.07](../SPECIFICATION.md#L421) | Monotonía entre umbrales. | Implementado y verificado | tests/test_audit.py y test_research.py. Futuros excluidos, conteos, monotonía y recálculo. |
| [18.08](../SPECIFICATION.md#L422) | Coherencia matemática. | Implementado y verificado | tests/test_audit.py y test_research.py. Futuros excluidos, conteos, monotonía y recálculo. |
| [18.09](../SPECIFICATION.md#L423) | Reproducibilidad de simulaciones. | Implementado y verificado | Pruebas de semillas, faltantes, estados HTTP, espera y dependencia de compañeros. |
| [18.10](../SPECIFICATION.md#L424) | Manejo de datos faltantes. | Implementado y verificado | Pruebas de semillas, faltantes, estados HTTP, espera y dependencia de compañeros. |
| [18.11](../SPECIFICATION.md#L425) | Reintentos y errores de fuentes. | Implementado y verificado | Pruebas de semillas, faltantes, estados HTTP, espera y dependencia de compañeros. |
| [18.12](../SPECIFICATION.md#L426) | Dependencias estadísticas. | Implementado y verificado | Pruebas de semillas, faltantes, estados HTTP, espera y dependencia de compañeros. |
| [18.13](../SPECIFICATION.md#L427) | Persistencia de resultados. | Implementado y verificado | SQLite, PostgreSQL, bloqueos, AppTest y navegación de las seis pestañas. |
| [18.14](../SPECIFICATION.md#L428) | Prevención de ejecuciones duplicadas. | Implementado y verificado | SQLite, PostgreSQL, bloqueos, AppTest y navegación de las seis pestañas. |
| [18.15](../SPECIFICATION.md#L429) | Funcionamiento del dashboard. | Implementado y verificado | SQLite, PostgreSQL, bloqueos, AppTest y navegación de las seis pestañas. |
| [18.16](../SPECIFICATION.md#L430) | Seguridad y ausencia de secretos. | Implementado y verificado | Escaneo local sin validación externa, inspección manual y prueba de errores censurados. No es una certificación absoluta. |
| [18.17](../SPECIFICATION.md#L431) | Generación completa de informes. | Implementado y verificado | Exportación y relectura, fixtures separados, resultados diferenciados en STATUS.md. |
| [18.18](../SPECIFICATION.md#L433) | Usar fixtures deterministas y datos sintéticos cuando una fuente externa no esté disponible. | Implementado y verificado | Exportación y relectura, fixtures separados, resultados diferenciados en STATUS.md. |
| [18.19](../SPECIFICATION.md#L435) | Distinguir claramente pruebas con fixtures de pruebas con fuentes reales. | Implementado y verificado | Exportación y relectura, fixtures separados, resultados diferenciados en STATUS.md. |

## 19. Estrategia de implementación

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [19.01](../SPECIFICATION.md#L439) | Comienza inspeccionando el repositorio y el entorno. | Implementado y verificado | Inspección inicial, documentos base y criterios del roadmap. |
| [19.02](../SPECIFICATION.md#L441) | Crea la especificación permanente, arquitectura, roadmap y criterios de aceptación. | Implementado y verificado | Inspección inicial, documentos base y criterios del roadmap. |
| [19.03](../SPECIFICATION.md#L443) | Después implementa una primera entrega vertical funcional que incluya adquisición real autorizada de datos NBA, almacenamiento, estadísticas reproducibles, baseline predictivo, pruebas, auditoría e informe. | Parcial | Recorrido real completado técnicamente. Permiso recurrente del proveedor sin acreditar. |
| [19.04](../SPECIFICATION.md#L445) | Investiga en paralelo la viabilidad de adquisición autorizada de cuotas, dado que constituye una dependencia crítica. | Implementado y verificado | Comprobación de acceso y alternativas de Betano en paralelo con ingeniería. |
| [19.05](../SPECIFICATION.md#L447) | Continúa con los componentes restantes dentro de las capacidades disponibles. | Implementado y verificado | Auditoría, casos rojos y correcciones versionadas. Solo se pidió intervención ante restricciones externas. |
| [19.06](../SPECIFICATION.md#L449) | No dejes funciones simuladas presentadas como funcionalidad terminada. | Implementado y verificado | Auditoría, casos rojos y correcciones versionadas. Solo se pidió intervención ante restricciones externas. |
| [19.07](../SPECIFICATION.md#L451) | Mantén actualizado STATUS.md con funcionalidades implementadas, verificadas, pendientes y bloqueadas. | Implementado y verificado | Auditoría, casos rojos y correcciones versionadas. Solo se pidió intervención ante restricciones externas. |
| [19.08](../SPECIFICATION.md#L453) | Cuando encuentres problemas recuperables, investiga y corrige antes de solicitar intervención. | Implementado y verificado | Auditoría, casos rojos y correcciones versionadas. Solo se pidió intervención ante restricciones externas. |
| [19.09](../SPECIFICATION.md#L455) | No solicites decisiones menores al propietario del producto cuando puedas resolverlas mediante criterios técnicos documentados. | Implementado y verificado | Auditoría, casos rojos y correcciones versionadas. Solo se pidió intervención ante restricciones externas. |
| [19.10](../SPECIFICATION.md#L457) | Trabaja en una rama independiente y prepara cambios revisables. No hagas despliegues de producción ni modificaciones destructivas sin autorización. | Implementado y verificado | Rama independiente publicada. Sin merge ni despliegue. |

## 20. Entregables de cada iteración

| ID | Requisito | Estado | Evidencia y alcance |
|---|---|---|---|
| [20.01](../SPECIFICATION.md#L463) | Funcionalidades implementadas. | Implementado y verificado | Entrega en español en STATUS.md, README, ROADMAP, AUDITORIA y matriz, con código y pruebas ejecutadas. |
| [20.02](../SPECIFICATION.md#L464) | Archivos creados o modificados. | Implementado y verificado | Entrega en español en STATUS.md, README, ROADMAP, AUDITORIA y matriz, con código y pruebas ejecutadas. |
| [20.03](../SPECIFICATION.md#L465) | Pruebas ejecutadas y resultados reales. | Implementado y verificado | Entrega en español en STATUS.md, README, ROADMAP, AUDITORIA y matriz, con código y pruebas ejecutadas. |
| [20.04](../SPECIFICATION.md#L466) | Fuentes verificadas. | Implementado y verificado | Entrega en español en STATUS.md, README, ROADMAP, AUDITORIA y matriz, con código y pruebas ejecutadas. |
| [20.05](../SPECIFICATION.md#L467) | Limitaciones y bloqueos. | Implementado y verificado | Entrega en español en STATUS.md, README, ROADMAP, AUDITORIA y matriz, con código y pruebas ejecutadas. |
| [20.06](../SPECIFICATION.md#L468) | Decisiones de arquitectura. | Implementado y verificado | Entrega en español en STATUS.md, README, ROADMAP, AUDITORIA y matriz, con código y pruebas ejecutadas. |
| [20.07](../SPECIFICATION.md#L469) | Riesgos detectados. | Implementado y verificado | Entrega en español en STATUS.md, README, ROADMAP, AUDITORIA y matriz, con código y pruebas ejecutadas. |
| [20.08](../SPECIFICATION.md#L470) | Próximos componentes. | Implementado y verificado | Entrega en español en STATUS.md, README, ROADMAP, AUDITORIA y matriz, con código y pruebas ejecutadas. |
| [20.09](../SPECIFICATION.md#L471) | Instrucciones reproducibles de ejecución. | Implementado y verificado | Entrega en español en STATUS.md, README, ROADMAP, AUDITORIA y matriz, con código y pruebas ejecutadas. |
| [20.10](../SPECIFICATION.md#L473) | Comienza ahora. No te limites a devolver un plan conceptual: crea los archivos, implementa código y ejecuta las pruebas que permita el entorno. | Implementado y verificado | Entrega en español en STATUS.md, README, ROADMAP, AUDITORIA y matriz, con código y pruebas ejecutadas. |
