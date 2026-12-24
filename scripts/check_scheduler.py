"""Condiciones mínimas del runner privado. Nunca imprimir la URL ni sus errores."""

import os

from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


def ready(value: str) -> bool:
    try:
        url = make_url(value)
        return bool(
            url.drivername == "postgresql+psycopg"
            and url.database
            and url.host
            and not url.host.startswith("/")
            and url.query.get("sslmode") == "verify-full"
            and not {"host", "hostaddr", "service"}.intersection(url.query)
        )
    except (ArgumentError, ValueError, TypeError):
        return False


if __name__ == "__main__" and not ready(os.getenv("QL_DATABASE_URL", "")):
    raise SystemExit("Se requiere PostgreSQL remoto con base, host y sslmode=verify-full.")
