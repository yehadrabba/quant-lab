#!/usr/bin/env bash
# Solo pruebas locales. PostgreSQL temporal aislado, sin puertos publicados ni volúmenes persistentes.
set -eu
pg=$(docker run -d --rm --network none --tmpfs /var/lib/postgresql/data -e POSTGRES_HOST_AUTH_METHOD=trust postgres:16-alpine)
trap 'docker stop "$pg" >/dev/null' EXIT
for i in $(seq 1 30); do
  if docker exec "$pg" pg_isready -h 127.0.0.1 -U postgres; then break; fi
  sleep 1
done
docker run -i --rm --network "container:$pg" -e QL_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1/postgres "${IMAGE:-quant-lab:dev}" python - <<'PY'
from quantlab.agents import Supervisor
from quantlab.persistence.store import *
from quantlab.contracts import Game,Team
from quantlab.config import now
from datetime import timedelta
t=now()
eng=engine()
migrate(eng)
with eng.begin() as c:
 for i in range(7):
  g=Game(id=str(i+1),home=Team(id='1',name='Test',score=10 if i<6 else None),away=Team(id='2',name='Fixture',score=8 if i<6 else None),season=2027,stage=2,start=t+timedelta(days=(i-6)*2,hours=2),state='final' if i<6 else 'pre')
  cap=Capture(origin='local:test',observed=t,fingerprint=digest(i),games=[g])
  assert save(c,cap)==1
  assert save(c,cap)==0
w=Supervisor()
print(w.run())
print(w.run())
with eng.begin() as c:
 assert len(list(c.execute(sa.select(db.predictions))))==1
 try:
  with c.begin_nested():c.execute(db.predictions.delete())
 except sa.exc.DBAPIError: print("PostgreSQL append-only OK")
 else: raise ValueError
PY
