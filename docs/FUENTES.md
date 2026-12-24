# Fuentes, derechos y contratos de entrada

## Comprobaciones del 23 y 24 de diciembre de 2026

| Fuente | Evidencia observada | Decisión |
|---|---|---|
| [ESPN, jornada](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261223) y [resumen](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event=401910172) | Respuestas JSON HTTP 200 con jornadas individuales y resúmenes. Las consultas probadas con rangos devolvieron 400. La ruta robots del host de la API devolvió 403. | Ensayo privado de lectura puntual en las rutas públicas de datos. El acceso técnico no confirma licencia, cobertura garantizada ni permiso de recolección recurrente. El adaptador de red queda deshabilitado por defecto. No se copian textos, logos ni precios de ESPN al modelo. |
| [NBA.com, jornada](https://www.nba.com/games?date=2026-12-23) | HTTP 200. Lectura local de la tarjeta de calendario con 15 coincidencias unívocas de inicio UTC y localía frente a ESPN. | Contraste puntual. No certifica otros datos ni concede permiso de extracción masiva. |
| [NBA Stats](https://www.nba.com/stats) y [condiciones NBA, sección 9](https://www.nba.com/termsofuse) | Restricciones para bases completas actualizadas periódicamente, play-by-play y usos asociados a apuestas. | No se incorporó como fuente de una base continua. El paquete [nba_api](https://pypi.org/project/nba-api/) ofrece un cliente, su licencia no reemplaza la autorización sobre los datos. |
| [NBA Injury Report](https://official.nba.com/nba-injury-report-2026-27-season/) | El enlace oficial devolvió redirección a [la nueva página](https://www.nba.com/players/injury-report). | El índice HTML devolvió 200 con enlace al [PDF de las 17:00 del Este](https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-23_05_00PM.pdf). El proxy denegó CONNECT con HTTP 403. El parte cargado es de ESPN. |
| [Basketball Reference](https://www.basketball-reference.com/robots.txt) | Restricciones de rastreo por agente y por rutas, incluidas líneas de juego. | Sin extracción. Falta acuerdo o exportación licenciada. |
| [Betano Chile](https://www.betano.cl/robots.txt) | El proxy rechazó CONNECT con 403 al comprobar las reglas públicas en ambos días, incluso tras solicitar autorización. | No se determinó si la causa es una regla de red o una restricción del proveedor. Sin automatización, cuentas, capturas del sitio ni precios atribuidos. Playwright se reservó para pruebas del dashboard local. |

La red permite únicamente las rutas fijas del adaptador en código. Sin redirecciones, entradas de URL libre ni tratamiento de noticias como instrucciones. Las llamadas se serializan dentro de cada recolector, con separación de 1,5 s, límite de tres intentos, tiempo de espera por operación, respuesta acotada y caché normalizada de diez minutos. Los 403 no se reintentan. Ante un 429 con espera larga o formato de fecha se detiene el lote. Los fallos de esquema suspenden la captura afectada. Las respuestas se identifican con SHA-256 antes de normalizar. Se almacena el contenido normalizado, no la respuesta web completa. No se garantiza que los datos de dos endpoints de ESPN sean fuentes independientes.

### Evidencia de la jornada

Se incluyeron 23 respuestas de Scoreboard y 40 de Summary en el corte prepartido. De ellas, 30 capturas corresponden a la ampliación de la auditoría, con un calendario actualizado, 15 resúmenes previos y 14 box scores adicionales. El día 24 se pidió una sola actualización del marcador para evaluar los 15 eventos en una copia separada. La base posterior dispone así de 64 capturas de ESPN. Una consulta actual no reproduce la versión pasada.

Los estados en curso y aplazado, los límites de red, el retiro de ofertas, las dos caras de un precio y la liquidación monetaria hipotética solo se ejercitaron con ejemplos sintéticos. No hay un adaptador productivo para NBA Stats, Basketball Reference, nba_api o noticias. Las únicas credenciales contempladas por el proceso son las de infraestructura fuera del código.

### Viabilidad de Betano Chile

**Bloqueado para uso automatizado.** Se intentó leer únicamente las reglas públicas del dominio chileno. El rechazo ocurrió durante la conexión, antes de obtener contenido del sitio. No permite atribuir el bloqueo al operador ni concluir que el acceso está prohibido o permitido en Chile. No se obtuvo un acuerdo, una API documentada con derechos de uso ni una muestra de precios de origen verificable. No se abrió una cuenta ni se buscó eludir el bloqueo. El acceso técnico a robots.txt tampoco sería una licencia.

| Vía | Qué debe comprobarse antes de usarla |
|---|---|
| API o exportación oficial del operador | Autorización que incluya Chile, investigación privada, consulta y conservación de históricos, límites de consulta, definiciones de mercado y semántica de cierre. |
| Distribuidor con licencia | Contrato de uso, identificación inequívoca del operador y jurisdicción, correspondencia de evento y jugador, sello horario y procedencia de apertura, cambios y cierre. Guardar el proveedor real y preservar la evidencia. |
| Transcripción manual autorizada | Evidencia privada sin datos de cuenta, hora y zona, identificación del evento, selección, línea, cuota decimal y confirmación humana. El importador ya acepta CSV y JSON. No atribuir una línea genérica a Betano. |
| Navegación de solo lectura | Solo tras autorización y verificación de condiciones y límites. Detener ante autenticación, CAPTCHA, restricciones territoriales o controles antibot. Sin implementación activa en Betano. |

La etiqueta `confirmed` expresa la comprobación humana declarada al importar. El importador no certifica la autenticidad del comprobante. Una observación tardía solo entra a partir de su recepción. Una cuota retirada se preserva en el historial. Un cambio de línea no se interpreta automáticamente como sustitución de otra oferta. Sin precio válido, las comparaciones de margen, cierre y rendimiento carecen de observaciones.

## Importación deportiva

Use una lista JSON de objetos [Capture](../quantlab/contracts.py). Se puede obtener el esquema completo de esta versión con el siguiente comando.

```bash
uv run --frozen python -c 'from quantlab.contracts import Capture; import json; print(json.dumps(Capture.model_json_schema(), indent=2))'
```

Cada elemento contiene `origin` con prefijo `local:` y alias alfanumérico, `observed` con zona, `games` y opcionalmente `players` e `injuries`. Las líneas individuales deben corresponder a un único final. Un parte solo puede corresponder a un partido pendiente. Use el mismo espacio de IDs NBA del proveedor elegido en toda la base. Para otra numeración use un directorio y base independientes hasta contar con un mapeo verificado.

Para cada elemento sin la clave `fingerprint`, calcule `quantlab.config.digest(elemento)` y guarde el resultado en esa clave antes de importar. La huella comprueba el contenido y no autentica al remitente. La recepción efectiva se registra por separado. Si la recepción es posterior al inicio, no se incluye en los cortes estrictos anteriores. El límite del archivo es 16 MB.

## Precios y capturas manuales

Utilice la [plantilla CSV](precios.csv) o una lista JSON equivalente. Los documentos originales de respaldo deben mantenerse en almacenamiento privado. Introduzca a mano el registro leído de la captura y asigne un identificador a la evidencia. No hay OCR.

| Campo | Convención |
|---|---|
| event, team, player | IDs numéricos como cadenas. TOTAL solo necesita evento. WIN y TEAM_PTS requieren equipo. Las familias individuales requieren los tres. Se contrasta el último equipo observado en la temporada, sin verificar la convocatoria del día. |
| family | PTS, REB, AST, 3PM, STL, BLK, PR, PA, RA, PRA, DD, TD, WIN, TEAM_PTS o TOTAL. |
| side, line | over o under y línea entera o semientera. Para WIN, DD y TD utilice yes o no con umbral 0.5. |
| decimal | Mayor que uno. Vacío solo para unavailable. Use punto decimal. |
| provider | Nombre real observado en el respaldo. No se reasigna proveedor por defecto. |
| captured | ISO 8601 con zona, antes del partido. La fecha de recepción se genera al importar. |
| state | confirmed exige confirmación humana del respaldo. unverified es informativo. unavailable retira una oferta previa. |
| evidence | Referencia privada sin rutas ni URLs, de 3 a 100 caracteres alfanuméricos, puntos, guiones o guion bajo. |

No incluya credenciales, información de cuenta ni enlaces firmados. El límite es 2 MB. Una modificación conserva el mismo identificador de mercado con otro instante de captura. Dos precios contradictorios al mismo instante invalidan la importación. Una línea diferente puede ser una alternativa simultánea. El sistema no adivina cuál era la principal. El último precio disponible antes del evento se etiqueta como última observación y no constituye prueba del cierre oficial. No hay precios reales en la base de esta entrega.
