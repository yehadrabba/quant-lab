# Auditoría técnica independiente · Quant Lab v3.0

**Jornada del 23 y evaluación del 24 de diciembre de 2026 · NBA · investigación privada y seguimiento en papel**

La implementación permite examinar una jornada prepartido con trazabilidad y abstenciones. **La operación diaria y la evaluación económica siguen bloqueadas.** Se resolvieron 15 predicciones registradas antes del inicio. No se obtuvo una sola cuota verificable. No se autoriza promover modelos ni ejecutar operaciones monetarias.

[Requisitos y evidencia](CUMPLIMIENTO.md) · [Matriz CSV](cumplimiento.csv) · [Proveedores](FUENTES.md) · [Operación](OPERACION.md) · [Estado](../STATUS.md)

## Alcance y método

Se revisaron la especificación, los documentos de operación, módulos de Python, contratos de entrada, consultas SQL, migraciones, panel, scripts, Docker, configuración y workflows. Se comparó la entrega inicial con las correcciones de la rama `audit/quant-lab-v3-review`. La base local de la primera entrega se conservó sin reescribir. Las nuevas capturas y la ejecución se realizaron sobre una copia separada. El árbol revisado de partida corresponde al commit `cb1d986`.

La independencia es de método. Se escribieron pruebas antes de corregir los defectos y un cálculo separado del estimador. [verify_evidence.py](../scripts/verify_evidence.py) usa únicamente la biblioteca estándar y los dos JSON exportados. Recalcula victorias ponderadas y referencia desde marcadores, cruza las fuentes, comprueba cronología y familias, reconstruye Brier, log loss y ECE y revisa el embargo de cada partición. Comparte los datos y las hipótesis declaradas con el sistema. No certifica que el proveedor sea correcto ni constituye una revisión por otra organización.

## Hallazgos reproducidos y correcciones

| Riesgo | Evidencia en la entrega de partida | Corrección y prueba de regresión |
|---|---|---|
| Alto · fuga temporal | El contrato permitía estadísticas y parciales antes del salto inicial. | Se rechazan estos campos en partidos previos. `test_no_pregame_performance`. |
| Alto · corrupción de variables | Claves arbitrarias en estadísticas del equipo podían sustituir campos calculados del registro. | Lista de estadísticas admisibles y restricciones del modelo. `test_team_stats_cannot_overwrite_log`. |
| Alto · coherencia deportiva | Se aceptaban desgloses imposibles de rebotes. | Conciliación de rebotes y tiros. `test_inconsistent_rebound_split`. |
| Medio · fallo de lote | Mezclar box scores con y sin rebote ofensivo causaba un error de clave. | Ventanas calculadas sobre variables disponibles con sus tamaños efectivos. `test_optional_rebounds_do_not_break_history`. |
| Alto · falsa conformidad | Desplazar juntos probabilidad y Monte Carlo superaba el control de consistencia. | Segundo cálculo escalar de probabilidad y margen, contraste de historial, referencia e histograma. `test_recompute_catches_consistent_wrong_numbers`. |
| Alto · omisión silenciosa | Faltaba un jugador tanto en el inventario como en su matriz y el auditor aceptaba el par. | Derivación independiente de IDs desde los box scores y el parte. `test_auditor_finds_omission_even_if_matrix_matches`. |
| Alto · sesgo de seguimiento | El primer pronóstico sin precio impedía resolver una observación cotizada posterior. | Se separan la primera estimación del evento y la primera válida por mercado completo. `test_first_quoted_forecast_after_unquoted`. |

Estas siete pruebas fallaron inicialmente. Las correcciones principales están en `454d5c7`. Además se reforzaron los recibos para registros de red y caché, los disparadores ante sustitución SQL, el bloqueo por archivo real de SQLite, la identidad reproducible del modelo y el tratamiento de jugadores que regresan a su equipo. La versión de la jornada y las pruebas ampliadas están en `9061e97`. La comprobación separada y los controles del runner están en `3b68d20`.

### Riesgos todavía abiertos

- **Alto.** La selección de jugadores se infiere con datos incompletos. Los estados de ESPN no certifican una convocatoria. El límite de antigüedad usa la hora de observación de la fuente. Una nueva consulta puede repetir un parte antiguo. Faltan confirmación por jugador, sustituciones y aprobación de la fuente para un uso continuo.
- **Alto.** La migración de capturas de la primera versión usa la observación como recibo cuando no había otro reloj. No puede probar la latencia inicial. Los nuevos recibos de la auditoría sí conservan por separado la llegada al laboratorio. Los sellos y huellas no autentican a terceros.
- **Alto.** El precio confirmado manualmente depende del respaldo humano. Una identificación por última afiliación no garantiza que el jugador esté convocado. El seguimiento no tiene un cierre oficial ni reglas completas de anulaciones. Faltan datos de mercado reales.
- **Medio.** Un enfrentamiento directo puede ponderarse en las dos muestras y en la masa previa de liga. La semilla común sirve para reproducir resultados, sin interpretar las extracciones de encuentros diferentes como una distribución conjunta de la jornada. Las variables de ritmo y uso se estiman. Los intervalos ignoran incertidumbre sobre parámetros, lesiones y disponibilidad.
- **Medio.** Un administrador de base puede alterar los controles. Falta aislar el rol de migración del escritor diario, probar restauración remota y medir crecimiento del historial, demoras del runner y coste del recálculo. El panel muestra un historial acotado.

## Experimento temporal de la jornada

Se eligió el día deportivo de Nueva York y se presentan las horas en Santiago, UTC−3 en la fecha estudiada. El primer partido empezaba a las 21:00 y el último a las 00:30 del 24 en Chile. Los tres cortes de lectura y el lote se completaron antes del inicio. La primera observación disponible era de las 18:44:46. No se registraron predicciones con horas artificialmente anteriores a la ejecución.

| Hora en Santiago | Capturas de ESPN disponibles | Eventos previstos | Interpretación |
|---|---:|---:|---|
| 17:00 | 0 | 0 conocidos | La hora objetivo de informe no tenía evidencia en esta base. Abstención. |
| 18:50:31 | 33 | 15 | Hora de las primeras predicciones originales almacenadas. |
| 19:00:58 | 33 | 15 | Reproducción del primer informe con el código corregido. 1.739 filas de cobertura. |
| 19:30:00 | 63 | 15 | Corte de referencia en lectura. Reconciliación con NBA.com. 5.607 filas. |
| 19:35:20 | 63 | 15 | Lote de supervisor con almacenamiento y exportación, antes del comienzo de los juegos. |

En el corte de referencia la última observación terminó a las 22:28:08 UTC y el último recibo fue de las 22:29:02 UTC. El contraste oficial se guardó a las 22:09:20 UTC, usando la hora de escritura del archivo como aproximación de recepción. Coinciden los 15 emparejamientos, localías y horas. El contraste no verifica por separado box scores, resultados históricos ni bajas. Se conservaron intactos los 15 originales lógicos. Su valor coincidió en los 15 casos con el recálculo. El modelo de equipos no usa partes médicos.

La primera entrega contaba 137 identidades, incluidas cinco que figuraban únicamente en el parte para sus equipos. La reproducción a las 19:00:58 separa 132 con registros de box score y cinco adicionales. Los 60 cruces de estas cinco identidades explican el aumento de 1.679 a 1.739 filas. Se conserva además una fila de rotación ausente para cada equipo sin box score cuando corresponde.

### Cobertura al corte de referencia

| Elemento | Evidencia | Límite |
|---|---|---|
| Calendario e historia | 23 consultas de jornadas, incluida una actualización, y 40 resúmenes. 22 fechas deportivas, 142 partidos únicos, 127 finales previos y 15 programados. | Ventana de diciembre, sin temporada completa. |
| Box scores | 24 de 127 finales. 600 registros, 502 participaciones y 98 DNP. 240 registros de titular. | 20 equipos con un box score, 6 con dos, 2 con tres y 2 con cinco. |
| Jugadores | 392 con registro, 52 solo DNP. 14 alcanzan cinco apariciones. 95 permiten comparar dos apariciones y se detectan seis cambios de titularidad. | El cambio es entre apariciones observadas. No demuestra un rol sostenido. |
| Disponibilidad | 109 entradas vigentes por hora de captura. 81 Out y 28 Day-To-Day. 69 sin historial con su equipo en la muestra. | Sin PDF oficial o garantía de vigencia individual. |
| Características | 500 estimaciones individuales de uso y 48 estimaciones de ritmo por equipo y partido. | Sin posesiones efectivas, defensores, viajes, noticias, entrenador, oportunidades o pases potenciales. |
| Familias | 461 identidades por equipo × 12 familias individuales + 15 eventos × 5 condiciones colectivas = 5.607 filas. | 4.392 sin datos suficientes, 972 excluidas por baja y 243 sin precio confirmado. Cero líneas evaluables. |

La cobertura mide el inventario observado. No demuestra que todas las entidades estuvieran disponibles en el mercado. Se excluyen las 12 familias de cada jugador marcado como baja. El inventario de mercado incluye puntos, rebotes, asistencias, triples, robos, bloqueos, cuatro combinaciones, dobles y triples dobles. Falta modelar segmentos y rotaciones completas.

## Evidencia estadística

El estimador ponderado y la referencia de liga se ejecutaron sobre datos reales. Hubo 10.000 extracciones de marcadores emparejados por encuentro, con semilla 12345. La mayor diferencia absoluta entre simulación y suma exacta fue de 1,16 puntos porcentuales. Para cada equipo elegible se buscó un par de compañeros con suficientes apariciones. Solo dos pares cumplieron los filtros, con cinco juegos conjuntos cada uno. Las correlaciones de puntos observadas fueron 0,135 y 0,128. El remuestreo conserva el vector de ambos jugadores en cada partido. Esas cifras no identifican minutos simultáneos, sustituciones, efectos causales ni dependencia entre todos los mercados.

**Al corte del 23 de diciembre.** Cero resultados originales resueltos, cero observaciones de precios y cero particiones históricas estrictas reales. Las capturas disponibles de los 127 finales son posteriores a sus cortes prepartido. Se probaron tres particiones estrictas con datos sintéticos.

**Reconstrucción retrospectiva.** 46 partidos elegibles y 81 excluidos. El predictor solo emplea partidos de la misma fase y temporada, iniciados más de 24 horas antes. Se ocultan las estadísticas del objetivo. Una revisión posterior de las fuentes puede sesgar esta comparación. Las métricas siguientes son descriptivas.

| Modelo de victoria local | Brier | Log loss | Error de calibración, cinco bandas |
|---|---:|---:|---:|
| Marcadores emparejados | 0,21512 | 0,62043 | 0,11263 |
| Referencia beta de liga | 0,24985 | 0,69286 | 0,02613 |

La referencia concentra sus 46 pronósticos en una sola banda ocupada. El modelo distribuye 6, 34 y 6 en tres bandas ocupadas. La mejora de Brier coexiste con un error de calibración mayor. El tamaño y la concentración impiden concluir superioridad prospectiva. No se ajustó un calibrador sobre estas observaciones.

El margen local presenta MAE 9,83 puntos, MSE 165,48 puntos² y cobertura del intervalo central nominal del 90 % en 41 de 46 juegos. La simulación tuvo Brier 0,21471. En 92 puntuaciones de equipo, Poisson produjo pérdida logarítmica media 3,828 y cobertura 85,9 %. La binomial negativa produjo 3,855 y 88,0 %. Esta última ajustó dispersión adicional en 48 casos y usó el límite Poisson en los otros 44. No se entrenaron regresiones, modelos jerárquicos, boosting ni modelos dinámicos de minutos.

## Evaluación posterior separada · 24 de diciembre de 2026

A las 11:50:21 de Santiago, con los originales ya registrados, se recibió una nueva consulta de ESPN Scoreboard. El lote `272508dee4da4131aeaf86384e564175` se ejecutó en una segunda copia de la base. Se conciliaron los 15 finales con los IDs, equipos, horarios y predicciones archivados. La base con el corte prepartido sigue intacta. Se conservaron 38 predicciones físicas y se registraron 30 evaluaciones de distintas versiones. Las métricas prospectivas cuentan una sola vez cada encuentro.

| Evaluación | n | Brier | Log loss | ECE en cinco bandas | MAE del margen | Cobertura central 90 % |
|---|---:|---:|---:|---:|---:|---:|
| Originales | 15 | 0,24171 | 0,67559 | 0,23065 | 16,64 | 11/15 |
| Referencia de liga para originales | 15 | 0,25182 | 0,69679 | 0,23721 | — | — |
| Walk-forward estricto | 15 | 0,24087 | 0,67424 | 0,23131 | 16,62 | 11/15 |
| Referencia de liga para el corte estricto | 15 | 0,25482 | 0,70280 | 0,24330 | — | — |

Hubo cuatro victorias locales en 15 encuentros. La probabilidad media del modelo era 49,7 %. El error de calibración es alto y la cobertura del intervalo fue 73,3 %. El Brier simulado de los originales fue 0,24143. El estricto usa el calendario disponible una hora antes de cada evento y un embargo de 24 horas sobre finales, por eso difiere del pronóstico original. Son los mismos encuentros y no deben sumarse como observaciones independientes. La reconstrucción posterior de 61 casos tampoco es una muestra nueva.

Se volvió a generar el JSON del corte de las 19:30 tras ingresar los resultados. Los bytes coinciden exactamente con el archivo prepartido. [paper_report.py](../scripts/paper_report.py) confrontó las probabilidades originales con los finales de la otra copia y recalculó Brier, log loss y cobertura sin entrenar el modelo. No hubo precios ni observaciones económicas en papel. La conclusión sobre el modelo sigue siendo provisional.

## Pruebas y seguridad

| Control | Resultado observado |
|---|---|
| Entrega inicial | 38 pruebas aprobadas. Siete regresiones nuevas fallaron antes de corregir. |
| Suite final en Python 3.12.14 | 57 aprobadas, sin omisiones. 15 de auditoría, 4 de operación, 22 de pipeline, 5 de investigación y 11 de fuentes. HTTP simulado y bases temporales. |
| Dependencias y formato | uv 0.13.9, resolución bloqueada, Ruff y formato conformes. |
| Ejecución real | SQLite íntegro, cero infracciones de claves foráneas. Lectura de los cuatro Parquet del lote y dos por cada corte. Los 15 controles del supervisor fueron satisfactorios. |
| Control separado | 63 fuentes, 15 probabilidades, 5.607 cruces y métricas de 46 reconstrucciones conciliadas. Se detectaron cuatro alteraciones en memoria de una probabilidad, una recepción, una fila de cobertura y un Brier. |
| Interfaz | Streamlit AppTest con datos sintéticos. Chromium con Playwright local recorrió seis pestañas del informe real sin excepción. |
| Docker y PostgreSQL | Imagen construida y lote sin red. PostgreSQL 16 efímero con fixtures, migración, carga doble, dos ejecuciones y bloqueo de borrado. |
| GitHub Actions | Dos workflows válidos contra el esquema local de check-jsonschema 0.35.0. La instalación de actionlint-py no obtuvo su binario por HTTP 403. CI de rama y PR confirmada en runners de GitHub, incluidos Docker y PostgreSQL. No se activó el flujo privado. |
| Privacidad | detect-secrets 1.5.0 sin verificación externa y revisión de patrones en archivos actuales e históricos. Sin indicios de secretos en contenido versionado. Los artefactos deportivos permanecen privados. |

El commit inicial de `main` contiene una dirección personal en los metadatos Git. También hay metadatos previos en ramas locales antiguas que se preservaron fuera de la publicación. Todos los commits nuevos de la rama revisada emplean la dirección noreply. No se reescribió el historial de `main`. El análisis no cubre secretos de servicios externos, archivos del propietario ajenos al repositorio, objetos remotos inaccesibles ni garantiza ausencia absoluta de datos sensibles.

## Publicación y decisiones

Se publicó una rama independiente por Git HTTPS. La creación mediante GraphQL devolvió HTTP 403. Tras actualizar el entorno se pudo abrir el [PR #1](https://github.com/yehadrabba/quant-lab/pull/1) mediante la API REST de GitHub y comprobar Actions. Sin merge, activación del ciclo diario ni despliegue. El [procedimiento operativo](OPERACION.md) documenta los controles que siguen pendientes.
