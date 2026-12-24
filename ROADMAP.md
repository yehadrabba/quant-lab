# Roadmap y criterios de aceptación · revisión del 24 de diciembre

La [matriz](docs/CUMPLIMIENTO.md) conserva la referencia a los veinte apartados de la especificación. El orden siguiente prioriza la evidencia que falta para evaluar el sistema.

## Verificado en esta iteración

- Ingesta puntual y corte prepartido real. Cruce de los 15 encuentros con el calendario de NBA.com. Reproducción de tres horas de corte, control independiente de métricas y prueba de invariancia al incorporar un resultado posterior.
- Persistencia local, migraciones, registros inmutables, deduplicación, bloqueo, exportación y panel. Prueba aislada con PostgreSQL 16 en Docker.
- Modelos de referencia, remuestreo conjunto, curvas descriptivas de calibración, dos modelos marginales de conteo, catálogo de 12 familias individuales y 3 colectivas. Importación de cuotas y resolución ensayadas con precios sintéticos.
- Revisión de seguridad, controles del runner y 57 pruebas aprobadas. CI de rama y PR aprobada. La evaluación posterior resolvió los 15 originales e identificó cobertura insuficiente del intervalo. Sin despliegue ni promoción de modelos.

## P0 · Evidencia y operación externa

| Trabajo | Se acepta cuando | Dependencia |
|---|---|---|
| Publicación y revisión | Revisión humana del PR #1 y aprobación explícita antes del merge | Revisión del propietario |
| Datos deportivos | Condiciones de uso y retención registradas, segundo proveedor autorizado y diferencias de calendario, resultados e identidad cuantificadas | Derechos de acceso, cobertura y conservación |
| Precios de Chile | Una observación real comprobable y otra posterior, correspondencia exacta de entidad y mercado, sellos de recepción, retirada y cierre diferenciados | Exportación oficial, licencia o registro manual autorizado |
| Ejecución diaria | Ensayo privado sobre PostgreSQL persistente, restauración comprobada, oportunidad de los cortes, alertas y rechazo de turnos duplicados | Variables de Actions, secreto de base, TLS y presupuesto |
| Seguimiento real | Ampliar los 15 originales resueltos a varias jornadas con métricas por horizonte y abstenciones. | Recepción posterior autorizada |

## P1 · Calidad deportiva

Extender el histórico a una temporada completa y medir cobertura por evento, equipo y jugador. Incorporar plantillas vigentes y cambios de equipo, partes oficiales versionados y revisiones previas al inicio. Separar DNP, baja, disponibilidad incierta y ausencia de reporte. Corroborar cambios de titularidad, entrenador, rol y volumen con fuentes independientes.

Con permisos suficientes, conciliar sustituciones y jugadas con minutos, posesiones compartidas y parciales. Medir descanso y viajes, oportunidades de rebote, asistencias potenciales, enfrentamientos defensivos y fatiga. Introducir segmentos solo con conciliación del total final. Reservar noticias a fuentes identificables con hora de publicación y revisión del contenido.

## P2 · Validación predictiva y modelos

- Acumular observaciones prepartido independientes. Separar entrenamiento, calibración y prueba temporal, con muestras emparejadas por mercado. Comparar referencia, distribución empírica, Poisson, binomial negativa, regresiones regularizadas, cuantiles y boosting. Modelos jerárquicos únicamente con datos suficientes.
- Incorporar modelos de minutos, volumen, oportunidades y sensibilidad de rotación por baja. Simular posesiones y producción conjunta condicionadas a disponibilidad. Medir cobertura de las distribuciones, no solo el error medio.
- Comparar con cierres certificados cuando existan. Mantener las referencias de última observación por separado. Repetir evaluación por equipo, jugador, familia, contexto y proveedor.
- Criterios de promoción propuestos para revisión humana. Dos temporadas fuera de muestra, al menos 500 observaciones emparejadas por familia, mejora de Brier y log loss con intervalo del 95 % por bloques favorable, cobertura del intervalo nominal del 90 % entre 87 y 93 %, auditoría limpia y aprobación expresa. No existe promoción automática. Los tamaños y límites son propuestas de ingeniería, sin respaldo empírico todavía.

## P3 · Escala y fútbol

Validar carga, recuperación de interrupciones de varios días, costes y monitorización del sistema remoto. Considerar un servicio gestionado si la latencia de los turnos en Actions resulta insuficiente. Definir entidades, alineaciones, árbitros, estilos, mercados y modelos específicos de fútbol, con fuentes y pruebas propias. Compartir solo orquestación, persistencia y componentes compatibles.
