# Dependencias de la entrega auditada

Python 3.12 bajo licencia PSF. El archivo uv.lock fija la resolución, versiones y huellas. La distribución de terceros puede incluir sus propios avisos. El código entregado no empaqueta los binarios de las dependencias.

| Paquete | Uso | Licencia principal |
|---|---|---|
| NumPy | Vectores, cuantiles y muestreo | BSD-3-Clause y avisos de componentes incluidos |
| pandas | Vistas tabulares | BSD-3-Clause |
| SciPy | Referencia beta y distribuciones de Poisson y binomial negativa | BSD-3-Clause y avisos incluidos |
| scikit-learn | Métricas y calibración descriptiva | BSD-3-Clause |
| Pydantic | Contratos y límites de entrada | MIT |
| SQLAlchemy, Alembic | Persistencia y migraciones | MIT |
| PyArrow | Parquet interoperable | Apache-2.0 |
| HTTPX | GET con tiempos de espera, límites y transportes de prueba | BSD-3-Clause |
| tzdata | Soporte IANA del horario de verano de Chile | Apache-2.0 |
| Streamlit, Plotly | Panel local y gráficos | Apache-2.0, MIT |
| pytest, Ruff | Pruebas y calidad | MIT |
| Playwright | Prueba local de interfaz con Chromium | Apache-2.0 |
| psycopg con binarios | Adaptador opcional de PostgreSQL | LGPL-3.0 y avisos de los binarios |
| uv | Resolución y sincronización | MIT o Apache-2.0 |

HTTPX permite probar fallos de red sin consultar proveedores. PyArrow habilita Parquet sin un segundo motor. tzdata hace reproducible la interpretación de zonas en entornos sin base de husos instalada. El navegador y los contenedores se instalan aparte. Las licencias de software no conceden derechos de reutilización de información deportiva.
