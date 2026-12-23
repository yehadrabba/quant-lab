from datetime import date, timedelta

import httpx
import pytest
from conftest import T

from quantlab.acquisition.espn import ESPN, SourceError, parse_board, parse_summary
from quantlab.config import local, stamp

DAY = date(2025, 1, 23)
META = {"observed": T, "fingerprint": "a" * 64, "origin": "local:test"}


def raw():
    rows = [
        {
            "team": {"id": str(i), "displayName": s},
            "id": str(i),
            "homeAway": s,
            "score": str(n),
            "linescores": [{"value": n}],
        }
        for i, s, n in [(2, "away", 8), (1, "home", 10)]
    ]
    return {
        "leagues": [{"abbreviation": "NBA"}],
        "events": [
            {
                "uid": "s:40~l:46~e:7",
                "id": "7",
                "season": {"year": 2025, "type": 2},
                "competitions": [
                    {
                        "date": "2025-01-24T01:00Z",
                        "id": "7",
                        "competitors": rows,
                        "status": {
                            "type": {"name": "STATUS_FINAL", "state": "post", "completed": True}
                        },
                    }
                ],
            }
        ],
    }


def test_real_schema_variants_no_future_injury():
    data = raw()
    assert parse_board(data, DAY, **META).games[0].home.id == "1"
    header = data["events"][0]
    parts = []
    for row in header["competitions"][0]["competitors"]:
        n = int(row["score"])
        row["linescores"] = [{"displayValue": str(n)}]
        parts.append(
            {
                "team": row["team"],
                "statistics": [
                    {
                        "labels": [
                            "MIN",
                            "PTS",
                            "FG",
                            "3PT",
                            "FT",
                            "REB",
                            "AST",
                            "TO",
                            "STL",
                            "BLK",
                            "OREB",
                            "DREB",
                            "PF",
                        ],
                        "athletes": [
                            {
                                "athlete": {"id": row["id"], "displayName": "Fixture"},
                                "starter": True,
                                "didNotPlay": False,
                                "stats": ["21:30", str(n), f"{n // 2}-8", "0-0", "0-0"] + ["0"] * 8,
                            }
                        ],
                    }
                ],
            }
        )
    cap = parse_summary(
        {"header": header, "boxscore": {"players": parts}, "injuries": [{"date": "2099"}]},
        "7",
        **META,
    )
    assert len(cap.players) == 2 and not cap.injuries and cap.players[0].minutes == 21.5
    with pytest.raises(ValueError):
        parse_summary({"header": header}, "8", **META)
    data["events"][0]["competitions"][0]["competitors"][0]["score"] = "99"
    with pytest.raises(ValueError):
        parse_board(data, DAY, **META)


def test_clock_and_dst():
    assert local("2025-01-01T03:00:00+00:00").endswith("00:00 -0300")
    assert local("2025-07-01T04:00:00+00:00").endswith("00:00 -0400")
    with pytest.raises(ValueError):
        stamp(T.replace(tzinfo=None))
    with pytest.raises(ValueError):
        parse_board(raw(), DAY + timedelta(days=1), **META)


def test_retry_limit_ttl(tmp_path):
    requests = []
    waits = []

    def handle(req):
        requests.append(req)
        assert req.method == "GET" and req.url.host == "site.api.espn.com"
        if len(requests) == 1:
            raise httpx.ReadTimeout("offline")
        if len(requests) == 2:
            return httpx.Response(429, headers={"Retry-After": "4"})
        return httpx.Response(200, json=raw())

    clock = [T]
    src = ESPN(
        tmp_path, transport=httpx.MockTransport(handle), wait=waits.append, clock=lambda: clock[0]
    )
    assert src.board(DAY) == src.board(DAY)
    assert len(requests) == 3 and 4 in waits
    clock[0] += timedelta(minutes=11)
    assert src.board(DAY).observed == clock[0] and len(requests) == 4
    with pytest.raises(ValueError):
        src.summary("7&other=9")


@pytest.mark.parametrize(("code", "calls"), [(302, 1), (403, 1), (200, 1), (503, 3), (429, 1)])
def test_stop_on_error(tmp_path, code, calls):
    requests = []

    def bad(req):
        requests.append(req)
        return httpx.Response(
            code, json={"schema": "unknown"}, headers={"Retry-After": "180"} if code == 429 else {}
        )

    src = ESPN(tmp_path, transport=httpx.MockTransport(bad), wait=lambda _: None)
    with pytest.raises(SourceError):
        src.board(DAY)
    assert len(requests) == calls and not list(tmp_path.glob("*.json"))


def test_pregame_injury_timestamp():
    header = raw()["events"][0]
    header["competitions"][0]["date"] = "2025-01-25T21:00Z"
    header["competitions"][0]["status"]["type"].update(
        state="pre", name="STATUS_SCHEDULED", completed=False
    )
    inj = {
        "athlete": {"id": "8", "displayName": "Jugador"},
        "status": "Out",
        "date": "2025-01-25T17:00Z",
    }
    payload = {"header": header, "injuries": [{"team": {"id": "1"}, "injuries": [inj]}]}
    assert len(parse_summary(payload, "7", **META).injuries) == 1
    inj["date"] = "2025-01-26T17:00Z"
    with pytest.raises(ValueError):
        parse_summary(payload, "7", **META)


@pytest.mark.parametrize(
    ("name", "state", "expected"),
    [("STATUS_IN_PROGRESS", "in", "live"), ("STATUS_POSTPONED", "pre", "inactive")],
)
def test_other_game_states(name, state, expected):
    data = raw()
    data["events"][0]["competitions"][0]["status"]["type"].update(
        name=name, state=state, completed=False
    )
    assert parse_board(data, DAY, **META).games[0].state == expected
