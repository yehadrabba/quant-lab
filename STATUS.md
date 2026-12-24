# Estado de Quant Lab · 24 de diciembre de 2026

**Investigación NBA operativa en local. Primera jornada resuelta. Sin cuotas reales ni operación diaria en la nube.** Rama `audit/quant-lab-v3-review`, con destino `main`. No se hizo merge ni se desplegó el sistema. [Pull Request #1](https://github.com/yehadrabba/quant-lab/pull/1) abierto hacia main.

[Auditoría técnica](docs/AUDITORIA.md) · [Matriz completa](docs/CUMPLIMIENTO.md) · [CSV](docs/cumplimiento.csv) · [Fuentes](docs/FUENTES.md) · [Operación](docs/OPERACION.md) · [Próximos criterios](ROADMAP.md)

## Cumplimiento

Se clasificaron los 289 párrafos y viñetas de los veinte apartados. **178 implementados y verificados, 81 parciales, 23 pendientes y 7 bloqueados.** El recuento da el mismo peso formal a cada fila. La falta de precios y de una serie prospectiva extensa impide considerar terminada la plataforma.

## Jornada y seguimiento

| Indicador | Resultado |
|---|---|
| Corte objetivo de las 17:00 de Santiago | Sin capturas en la base. No se generó un histórico artificial. |
| Primeros originales y revisión | 15 pronósticos a las 18:50:31. Reproducción de lectura a las 19:30. Mismos valores en los 15 encuentros. |
| Supervisor | Lote `3aa8ddc314a74c69ac42105d722b41d2` a las 19:35:20. Primer inicio programado a las 21:00. |
| Fuentes reales | 63 capturas de ESPN. Cruce puntual con NBA.com de rivales, localía y horarios en los 15 eventos. |
| Muestra | 127 finales previos, 24 con box scores, 600 líneas, 392 jugadores con registro. Solo 14 con cinco participaciones o más. |
| Disponibilidad | 109 entradas de ESPN, 81 bajas, 28 en evaluación y 69 sin historial con el equipo. Falta confirmación oficial. |
| Cobertura | 5.607 filas. 4.392 sin base suficiente, 972 excluidas y 243 sin precio confirmado. |
| Al corte del 23 | 15 pendientes, cero resultados prospectivos, cero casos estrictos históricos y cero precios reales. |
| Evaluación en base separada del 24, 11:50:21 de Santiago | 15 originales resueltos. Brier 0,2417 frente a 0,2518. MAE 16,64 puntos. Cobertura 11/15. Sin retorno ni cierre. |
| Validación con una hora de antelación | 15 partidos con calendario previo. Brier 0,2409 frente a 0,2548. El corte original reproducido después de los resultados es idéntico byte por byte. |
| Reconstrucción descriptiva | 46 partidos, Brier 0,215 frente a 0,250 y error de calibración 0,113 frente a 0,026. Ninguna promoción. |

El informe previo `509abf06027746fea7e8275b3f692f7f` sigue disponible en la base inicial. Se corrigió el recuento anterior de jugadores. Había 132 en los box scores y cinco adicionales en el parte. Ocho duplicados físicos por orden SQL permanecen inmutables y se agrupan al leer. En la copia revisada hay 38 registros físicos de predicciones, incluidos esos ocho y 15 nuevos cálculos versionados. Para evaluar el resultado colectivo se conserva un original por evento y horario.

## Cambios y verificación

- Se revisaron y corrigieron contratos, historial individual, recibos, bloqueo SQLite, protección frente a reemplazos, auditoría independiente, resolución de precios y cobertura de ausencias. Nuevos módulos [review.py](quantlab/review.py) y [calendar.py](quantlab/acquisition/calendar.py).
- Se incorporaron uso y ritmo estimados, correlación observada entre compañeros, puntuación de Poisson y binomial negativa, error de calibración y huella del código. La simulación remuestrea pares y usa 10.000 extracciones por evento. Sin ajuste de equipo por bajas ni estimador de minutos futuros.
- Se ampliaron [pruebas de auditoría](tests/test_audit.py), [pruebas de operación](tests/test_operations.py), [comprobación de evidencia](scripts/verify_evidence.py), [seguimiento de originales](scripts/paper_report.py), [control de TLS](scripts/check_scheduler.py) y [workflows](.github/workflows). Se actualizaron README, arquitectura, documentación técnica y roadmap.
- Pytest pasó de 38 a 57 casos. Las siete regresiones inicialmente fallidas fueron corregidas. Ruff, formato, SQLite, Parquet, Docker sin red, PostgreSQL 16 aislado y seis pestañas del panel local verificados. Esquema de Actions válido. CI de la rama y del PR verificadas en GitHub, incluido PostgreSQL. Ciclo diario sin activar.
- El análisis de contenido e historial no arrojó credenciales. El autor histórico de `main` conserva un correo personal. Los commits nuevos emplean noreply. Los datos y respaldos están excluidos de Git.

## Límites que requieren resolución externa

1. Conseguir autorización de uso continuo para las fuentes y precios. El proxy impidió leer las reglas de Betano Chile y el PDF de lesiones. Solo se admiten registros de precios autorizados y respaldados por el operador o la fuente identificada.
2. Revisar el PR abierto. La integración a main queda sujeta a revisión humana.
3. Antes de operar diariamente hacen falta aprobación de infraestructura, PostgreSQL persistente con TLS, secretos y variables del repositorio, prueba de restauración y validación de los runners. Los pasos y riesgos están en [OPERACION.md](docs/OPERACION.md).
