import json
import os
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field

LOCAL = ZoneInfo("America/Santiago")
SPORT_DAY = ZoneInfo("America/New_York")
ROOT = Path(__file__).resolve().parents[1]
VERSION = "3.0.0a1"


class Config(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    seed: int = Field(12345, ge=0)
    samples: int = Field(10000, ge=1000, le=100000)
    minimum: int = Field(5, ge=2, le=20)
    freshness_minutes: int = Field(90, ge=1, le=720)
    price_minutes: int = Field(30, ge=1, le=1440)
    horizon_hours: int = Field(36, ge=1, le=120)
    steps: dict[
        Literal["evaluate", "collect", "refresh", "model", "report", "weekly"],
        Annotated[str, Field(pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")],
    ] = {
        "evaluate": "08:00",
        "collect": "09:00",
        "refresh": "12:00",
        "model": "15:00",
        "report": "17:00",
        "weekly": "18:00",
    }


def home():
    return Path(os.getenv("QL_HOME", ROOT / "var")).resolve()


def settings():
    path = home() / "config.json"
    return Config.model_validate_json(path.read_bytes()) if path.exists() else Config()


def now():
    return datetime.now(UTC)


def stamp(value: datetime):
    if value.utcoffset() is None:
        raise ValueError("Se requiere zona horaria")
    return value.astimezone(UTC).isoformat(timespec="microseconds")


def local(value: str):
    return datetime.fromisoformat(value).astimezone(LOCAL).strftime("%Y-%m-%d %H:%M %z")


def digest(data):
    return sha256(
        json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
    ).hexdigest()


def implementation():
    """Huella de las fuentes Python y resolución de paquetes con las que se calculó."""
    files = sorted((ROOT / "quantlab").rglob("*.py")) + [ROOT / "uv.lock"]
    return digest(
        {f.relative_to(ROOT).as_posix(): sha256(f.read_bytes()).hexdigest() for f in files}
    )
