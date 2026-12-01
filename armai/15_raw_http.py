"""Interazione diretta con le API HTTP tramite ``urllib`` (senza utilizzare ``armai_http.py``).

Equivalente con curl (simulatore locale senza PIN):
    curl -X POST http://127.0.0.1:8000/api/v1/control -H "Content-Type: application/json" \
         -d '{"pin": "", "name": "curl"}'
    curl -X POST http://127.0.0.1:8000/api/v1/actions/move_to -H "Authorization: Bearer TOKEN" \
         -H "Content-Type: application/json" -d '{"x_mm": 180, "y_mm": 0, "z_mm": 120}'
"""

import getpass
import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("ARMAI_URL", "http://127.0.0.1:8000") + "/api/v1"


def http(method, path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.load(resp)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)


status, control = http("GET", "/control")
pin = getpass.getpass("PIN: ") if control["pin_required"] else ""
status, reply = http("POST", "/control", {"pin": pin, "name": "example15"})
print(status, "control taken" if status == 200 else reply)
token = reply.get("token")

status, reply = http("POST", "/actions/move_to", {"x_mm": 180, "y_mm": 0, "z_mm": 120}, token)
print(status, reply["ok"], reply.get("error"))
while http("GET", "/state")[1]["result"]["state"] == "moving":
    time.sleep(0.1)

print(http("DELETE", "/control", token=token))
