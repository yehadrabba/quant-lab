# Estado de Quant Lab · 23 de diciembre de 2026

**Entrega vertical NBA verificada en la rama local feature/quant-lab-v3.** El conjunto íntegro de requisitos de la especificación continúa en desarrollo. No hubo despliegue, ejecución monetaria, publicación ni cambios en automatizaciones externas.

## Corte real de investigación

Identificador `509abf06027746fea7e8275b3f692f7f`, 19:00 de Santiago, 22:00 UTC. Los documentos privados están en `var/reports/509abf06027746fea7e8275b3f692f7f/` dentro del espacio de trabajo y se excluyen del repositorio.

| Evidencia | Resultado |
|---|---|
| Muestra de ESPN | 22 fechas deportivas del 2 al 23 de diciembre de 2026, 10 resúmenes finales y un resumen prepartido. 33 capturas. |
| Partidos únicos | 142 de 30 equipos. 127 finales y 15 programados. |
| Líneas individuales | 248 registros de 137 jugadores, incluidos DNP. Ocho entradas de disponibilidad de ESPN en un partido. |
| Predicciones | 15 únicas, registradas antes del inicio. 10.000 remuestreos por evento y semilla 12345. Diferencia máxima entre estimación directa y simulada de 1,16 puntos porcentuales. |
| Cobertura | 1.679 filas. 1.436 sin datos suficientes y 243 sin precio confirmado. La matriz no acredita rotaciones completas. |
| Seguimiento prospectivo | Cero originales resueltos y cero cortes históricos estrictos elegibles. No se ha demostrado precisión prospectiva. |
| Reconstrucción con información capturada posteriormente | 46 partidos. Brier 0,215 frente a 0,250 de la referencia. Log loss 0,620 frente a 0,693. MAE del margen 9,8 puntos, MSE 165,5 y cobertura del intervalo central 89 %. No usar para seleccionar el modelo. |
| Cuotas | Ningún precio real. Sin resultados monetarios ni evidencia de rentabilidad. |

Las capturas de una fuente pública verifican su disponibilidad técnica. No se acreditó licencia para uso continuo. No hubo contraste con un segundo proveedor independiente. Consulte [evidencia por fuente](docs/FUENTES.md).

## Verificación de esta versión

- 38 pruebas Pytest aprobadas en Python 3.12, con ejemplos sintéticos y transporte HTTP simulado. Ruff sin hallazgos y formato conforme. Resolución uv.lock comprobada.
- En la muestra real se releyeron cuatro Parquet, el informe y el JSON. SQLite devolvió integridad correcta y ninguna violación de claves foráneas. Las dos últimas ejecuciones dieron los mismos detalles, auditorías y métricas.
- Se corrigió una discrepancia de orden de SQL que había originado ocho copias de pronósticos equivalentes. Permanecen 23 registros físicos inmutables, enlazados a 15 originales lógicos. La auditoría identifica cada copia. Las dos repeticiones posteriores no añadieron registros. Panel y evaluación cuentan los originales.
- Docker ejecutó el lote sin red. PostgreSQL 16 en contenedor efímero y con datos sintéticos pasó migraciones, doble carga, doble ejecución y protección frente a borrado. Se corrigió la detección de duplicados con RETURNING. No se ha ensayado un despliegue persistente.
- Streamlit AppTest comprobó vistas vacías y pobladas. Playwright recorrió las seis pestañas en Chromium local con el informe real y gráficos Plotly. No se utilizó un navegador en Betano.
- La planificación y sus ventanas se probaron localmente. Los dos workflows se prepararon para revisión. No se ejecutaron en GitHub. El flujo programado está condicionado a habilitación, permiso de proveedor y PostgreSQL.

## Implementado

Los módulos de configuración, adquisición, persistencia, características, simulación, evaluación, cobertura, agentes deterministas, monitoreo, backtesting, informes y dashboard están en [quantlab](quantlab) y [dashboard.py](dashboard.py). Hay dos migraciones, importadores CSV y JSON, exportación analítica, control de concurrencia y reintento de turnos. La [guía de uso](README.md) contiene comandos y configuración. [Dependencias](docs/DEPENDENCIAS.md) recoge las licencias.

## Bloqueos y próximos pasos

1. Prioridad alta. Obtener acceso de uso continuado a información deportiva y precios verificables. El proxy rechazó la consulta de reglas de Betano Chile con HTTP 403. Sigue disponible la transcripción manual con respaldo. Sin OCR, acceso autenticado ni elusión de protecciones.
2. Conciliar una temporada completa, plantillas vigentes y cambios de equipo con otra fuente autorizada. Faltan sincronización oficial de lesiones, play-by-play, noticias, viajes, cambios de entrenador y cobertura fiable por segmentos. Las posesiones son aproximaciones. Falta validar uso, pace, oportunidades, asistentes potenciales, defensores y minutos realmente compartidos.
3. Ampliar el historial prospectivo y evaluar incertidumbre de parámetros, sensibilidad a bajas y cambios de minutos, regresión, modelos de conteo y calibración temporal. Quedan pendientes el cierre oficial de precios y la validación por contexto de mercado con observaciones reales.
4. Verificar recuperación y retención a largo plazo, permisos de infraestructura, latencia de jobs y coste. Validar en GitHub únicamente cuando corresponda activar los flujos. La extensión a fútbol está diseñada a nivel de interfaces y separación de responsabilidades, sin modelos de fútbol desplegados.
