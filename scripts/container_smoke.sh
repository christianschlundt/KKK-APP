#!/usr/bin/env bash
# Run an already built KKK-App image with synthetic data, no network and no published port.
set -euo pipefail

image="${1:-kkk-app:smoke}"
export DEMO_PASSWORD
DEMO_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
id="$(python3 -c 'import secrets; print(secrets.token_hex(6))')"
container="kkk-smoke-$id"
restored="$container-restored"
data="$container-data"
backup="$container-backup"
cleanup() {
  docker rm -f "$container" "$restored" >/dev/null 2>&1 || true
  docker volume rm "$data" "$backup" >/dev/null 2>&1 || true
}
trap cleanup EXIT

docker volume create "$data" >/dev/null
docker volume create "$backup" >/dev/null

start() {
  docker run -d --network none --cap-drop ALL --security-opt no-new-privileges     --name "$1" --mount "type=volume,src=$2,dst=/data"     -e DEMO_PASSWORD -e PUBLIC_ORIGIN=https://container.example.test -e AI_ENABLED=0     -e AI_MONTH_LIMIT=0 -e AI_DAY_LIMIT=0 "$image" >/dev/null
  docker exec "$1" python scripts/preflight.py
}

check() {
  docker exec -i "$1" python - "$2" <<'PY'
import base64
import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

assert os.getuid() != 0, 'App must run as an unprivileged user'
origin = os.environ['PUBLIC_ORIGIN']
auth = 'Basic ' + base64.b64encode(('demo:' + os.environ['DEMO_PASSWORD']).encode()).decode()

def request(path, authenticated=True, payload=None):
    headers = {'Authorization': auth} if authenticated else {}
    if payload is not None:
        headers.update({'Origin': origin, 'Content-Type': 'application/json'})
    body = None if payload is None else json.dumps(payload).encode()
    with urlopen(Request('http://127.0.0.1:8000' + path, data=body, headers=headers), timeout=3) as response:
        return json.load(response)

for _ in range(80):
    try:
        request('/api/state', authenticated=False)
    except HTTPError as exc:
        assert exc.code == 401, exc
        break
    except (URLError, ConnectionError):
        time.sleep(.125)
    else:
        raise AssertionError('Unauthenticated access was not denied')
else:
    raise AssertionError('Uvicorn did not start')

usage = request('/api/usage')
assert not usage['enabled']
assert usage['calls'] == usage['monthly_limit'] == usage['daily_limit'] == 0
assert set(usage['modalities']) == {'text', 'image', 'audio'}
assert all(all(value == 0 for value in stats.values()) for stats in usage['modalities'].values())

item_name = 'Synthetisches Testteil'
dimensions = [30, 22, 4]
if sys.argv[1] == 'seed':
    item = request('/api/items', payload={'name': item_name, 'category': 'other', 'grams': 100,
                                         'source': 'measured', 'dimensions_cm': dimensions})
    trip = request('/api/trips', payload={
        'destination': 'Testreise', 'start': '2027-01-01', 'end': '2027-01-02',
        'occasions': [{'name': 'Testanlass'}], 'required': [item['id']],
        'bags': [{'id': kind, 'kind': kind, 'limit': 2000, 'tare': 100} for kind in ('hand', 'checked')],
    })
    url = f'/api/trips/{trip["id"]}'
    approved = request(url + '/approve', payload={'ids': []})
    assert approved['packing']['assigned'][item['id']] == 'hand'
    revision = request('/api/state')['pack_plan_revisions'][trip['id']]
    path = url + '/actual/' + item['id']
    request(path, payload={'checked': True, 'plan_revision': revision})
    request(path + '/bag', payload={'plan_revision': revision, 'from_bag': 'hand', 'to_bag': 'checked'})
state = request('/api/state')
items = state['items']
assert [item['name'] for item in items] == [item_name]
assert items[0]['dimensions_cm'] == dimensions
trip = state['trips'][0]
assert trip['packing']['assigned'] == {items[0]['id']: 'hand'}
assert trip['actual_bags'] == {items[0]['id']: 'checked'}
PY
}

start "$container" "$data"
check "$container" seed
docker restart "$container" >/dev/null
check "$container" verify

docker exec -i "$container" python - <<'PY'
import sqlite3
from contextlib import closing

with closing(sqlite3.connect('/data/kkk.sqlite3')) as source:
    with closing(sqlite3.connect('/data/backup.sqlite3')) as backup:
        source.backup(backup)
        assert backup.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
PY
docker rm -f "$container" >/dev/null

docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges   --mount "type=volume,src=$data,dst=/source,readonly"   --mount "type=volume,src=$backup,dst=/data"   --entrypoint sh "$image" -c 'cp /source/backup.sqlite3 /data/kkk.sqlite3'
start "$restored" "$backup"
check "$restored" verify
echo 'Container-Smoke bestanden: Zugriffsschutz, Preflight, Neustart, SQLite-Persistenz und Restore.'
