# Plan y criterios de aceptación

## 1 · Primer recorrido NBA
- Adquirir una muestra real con trazabilidad. Fallar ante cambios de esquema, agotar un presupuesto finito de reintentos y respetar restricciones. Verificar jornada, local, visitante, estado y consistencia del resultado.
- Repetir migración y carga sin duplicar observaciones idénticas. Poder recuperar el estado conocido a una hora UTC y mostrarlo en Santiago.
- Recalcular a mano recuentos, ventanas, umbrales, métricas e intervalos con ejemplos pequeños. Probar que cambiar un dato futuro no modifica el pasado.
- Ejecutar una línea base, simulación reproducible con dependencia, auditoría, backtest progresivo e informe real. Registrar abstenciones. No llamar pronóstico en vivo a una reconstrucción.

## 2 · Cobertura y evidencia
- Conciliar IDs de equipos, jugadores y partidos. Probar ausencia de datos, jugadores secundarios, DNP y cambios de titularidad. Contrastar la suma de puntos del box score con el marcador.
- Aceptar precios solo con correspondencia única y origen declarado. Separar disponibilidad, verificación, variaciones y cierre. Probar errores y ambos lados de una línea. Bloquear la automatización sin licencia.
- Obtener un proveedor con permiso recurrente, contrastar una temporada completa con una segunda fuente y medir omisiones. Validar rotaciones reales, lesiones con vigencia y segmentos antes de incorporarlos.

## 3 · Validación y operación
- Probar dashboard vacío y poblado, ejecución repetida, recuperación de fallas, exclusión concurrente, integridad de archivos y ausencia de secretos.
- Verificar migración y persistencia PostgreSQL, restauración, reloj chileno y ejecución programada aislada antes de activación. Revisar permisos y retención del proveedor.
- Evaluar Poisson, binomial negativa, regresiones, modelos de minutos, cuantiles y boosting en los mismos cortes. Reservar calibración y prueba temporal separadas. Ningún ascenso automático. Exigir dos temporadas fuera de muestra, al menos 500 observaciones emparejadas por familia, mejora de Brier y log loss con intervalo por bloques del 95 % favorable, cobertura de intervalo del 90 % entre 87 y 93 %, auditoría limpia y aprobación humana. Son criterios propuestos, no evidencia de rendimiento.

## 4 · Fútbol
Definir adaptador y validadores propios. Exigir fuentes autorizadas, taxonomía específica y pruebas independientes antes de habilitarlo.
