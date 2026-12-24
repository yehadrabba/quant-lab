from datetime import date
from typing import Annotated, Literal, Protocol, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator

Identifier = Annotated[str, StringConstraints(pattern=r"^[1-9][0-9]{0,14}$")]
Name = Annotated[
    str, StringConstraints(min_length=1, max_length=100, pattern=r"^[\p{L}\p{M}0-9 .’'()\-]+$")
]
Count = Annotated[int, Field(ge=0, le=300)]
PLAYER = ("PTS", "REB", "AST", "3PM", "STL", "BLK", "PR", "PA", "RA", "PRA", "DD", "TD")
TEAM = ("TEAM_PTS", "WIN")
EVENT = ("TOTAL",)


class Record(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)


class Team(Record):
    id: Identifier
    name: Name
    score: Count | None = None
    stats: dict[str, Count] = {}
    periods: list[Count] = []

    @model_validator(mode="after")
    def validate_stats(self) -> Self:
        allowed = {
            "points",
            "rebounds",
            "assists",
            "fieldGoalsMade",
            "fieldGoalsAttempted",
            "threePointFieldGoalsMade",
            "threePointFieldGoalsAttempted",
            "freeThrowsMade",
            "freeThrowsAttempted",
        }
        if self.stats.keys() - allowed:
            raise ValueError("Campo colectivo no admitido")
        for stat in ("fieldGoals", "threePointFieldGoals", "freeThrows"):
            if self.stats.get(stat + "Made", 0) > self.stats.get(stat + "Attempted", 300):
                raise ValueError("Tiros colectivos inconsistentes")
        return self


class Game(Record):
    id: Identifier
    season: int = Field(ge=1946, le=2200)
    stage: int = Field(ge=1, le=9)
    start: AwareDatetime
    state: Literal["pre", "live", "final", "inactive"]
    home: Team
    away: Team
    neutral: bool = False

    @model_validator(mode="after")
    def valid(self) -> Self:
        if self.home.id == self.away.id:
            raise ValueError("Identidad duplicada")
        for t in (self.home, self.away):
            if self.state == "pre" and (t.score is not None or t.periods or t.stats):
                raise ValueError("Marcador prematuro")
            if self.state == "final" and (
                t.score is None
                or (t.periods and sum(t.periods) != t.score)
                or t.stats.get("points", t.score) != t.score
            ):
                raise ValueError("Marcador inconsistente")
        if self.state == "final" and self.home.score == self.away.score:
            raise ValueError("Empate final NBA")
        return self


class Player(Record):
    player: Identifier
    name: Name
    team: Identifier
    starter: bool
    played: bool
    minutes: float | None = Field(None, ge=0, le=100)
    stats: dict[str, Count] = {}

    @model_validator(mode="after")
    def consistency(self) -> Self:
        s = self.stats
        if not self.played:
            if s or self.minutes is not None:
                raise ValueError("DNP con producción")
            return self
        if (
            self.minutes is None
            or not {
                "PTS",
                "REB",
                "AST",
                "3PM",
                "STL",
                "BLK",
                "FGM",
                "FGA",
                "3PA",
                "FTM",
                "FTA",
                "PF",
                "TO",
            }
            <= s.keys()
        ):
            raise ValueError("Línea incompleta")
        if s.keys() - {
            "PTS",
            "FGM",
            "FGA",
            "3PM",
            "3PA",
            "FTM",
            "FTA",
            "REB",
            "OREB",
            "DREB",
            "AST",
            "STL",
            "BLK",
            "TO",
            "PF",
        }:
            raise ValueError("Campo individual no admitido")
        if s.get("OREB", 0) + s.get("DREB", 0) > s["REB"] or (
            {"OREB", "DREB"} <= s.keys() and s["OREB"] + s["DREB"] != s["REB"]
        ):
            raise ValueError("Rebotes inconsistentes")
        if not (
            s["FGM"] - s["3PM"] <= s["FGA"] - s["3PA"]
            and s["3PM"] <= s["FGM"] <= s["FGA"]
            and s["3PM"] <= s["3PA"] <= s["FGA"]
            and s["FTM"] <= s["FTA"]
            and s["PTS"] == 2 * s["FGM"] + s["3PM"] + s["FTM"]
        ):
            raise ValueError("Tiros inconsistentes")
        return self


class Injury(Record):
    player: Identifier
    name: Name
    team: Identifier
    status: Name
    published: AwareDatetime


class Capture(Record):
    origin: str
    observed: AwareDatetime
    fingerprint: str = Field(pattern="^[a-f0-9]{64}$")
    games: list[Game]
    players: list[Player] = []
    injuries: list[Injury] = []

    @model_validator(mode="after")
    def check(self) -> Self:
        if len({g.id for g in self.games}) != len(self.games):
            raise ValueError("Evento duplicado")
        if any(g.state == "final" and g.start >= self.observed for g in self.games):
            raise ValueError("Final futuro")
        if self.players or self.injuries:
            (g,) = self.games
            if len({i.player for i in self.injuries}) != len(self.injuries):
                raise ValueError("Disponibilidad duplicada")
            if len({p.player for p in self.players}) != len(self.players):
                raise ValueError("Jugador duplicado")
            if any(p.team not in {g.home.id, g.away.id} for p in self.players + self.injuries):
                raise ValueError("Equipo ajeno")
            if self.players:
                for t in (g.home, g.away):
                    rows = [p for p in self.players if p.team == t.id]
                    if (
                        g.state != "final"
                        or not rows
                        or sum(p.stats.get("PTS", 0) for p in rows) != t.score
                    ):
                        raise ValueError("Box score no concilia")
            if any(i.published > self.observed for i in self.injuries) or (
                self.injuries and (g.state != "pre" or self.observed >= g.start)
            ):
                raise ValueError("Lesión fuera de corte")
        return self


class ScheduleSource(Protocol):
    def board(self, day: date) -> Capture: ...


class ForecastModel(Protocol):
    def estimate(self, history: list[Game], target: Game) -> dict | None: ...
