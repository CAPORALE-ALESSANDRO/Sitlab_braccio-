"""Client HTTP minimale per gli esempi ArmAI (basato esclusivamente sulla libreria standard).

Ogni funzione corrisponde direttamente a una richiesta HTTP/JSON verso ``/api/v1``.
Per l'integrazione diretta senza questo modulo vedere ``15_raw_http.py``.

Configurazione tramite variabili d'ambiente:

* ``ARMAI_URL``: URL base del server (default ``http://127.0.0.1:8000``, simulatore locale).
* ``ARMAI_PIN``: PIN di controllo; se omesso ma richiesto dal server, viene acquisito via prompt
  nascosto da terminale. Non memorizzare il PIN nel codice sorgente.
"""

import contextlib
import getpass
import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from typing import Any

BASE_URL = os.environ.get("ARMAI_URL", "http://127.0.0.1:8000").rstrip("/") + "/api/v1"
BUSY_STATES = {"starting", "moving", "parking"}


class ArmError(Exception):
    """Errore restituito dal server: ``code`` (es. ``unreachable``), ``message``, ``guard``."""

    def __init__(self, status: int, error: dict[str, Any]) -> None:
        self.status = status
        self.code = error.get("code", "unknown")
        self.guard = error.get("guard")
        self.details = error.get("details")
        super().__init__(f"[{status} {self.code}] {error.get('message', '')}")


def request(method: str, path: str, body: Any = None, token: str | None = None) -> Any:
    """Esegue una richiesta HTTP e restituisce il JSON; solleva ``ArmError`` su HTTP 4xx/5xx."""
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE_URL + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        payload = json.load(exc)
        raise ArmError(exc.code, payload.get("error") or {}) from None


def get(path: str) -> Any:
    return request("GET", path)


def post(path: str, body: Any = None, token: str | None = None) -> Any:
    return request("POST", path, {} if body is None else body, token)


def run_action(
    name: str, args: dict[str, Any] | None = None, token: str | None = None, dry_run: bool = False
) -> Any:
    """Invia ``POST /actions/<name>`` e restituisce ``result``; solleva ``ArmError`` se ``ok`` è False."""
    path = f"/actions/{name}" + ("?dry_run=true" if dry_run else "")
    reply = post(path, args, token)
    if not reply["ok"]:
        raise ArmError(200, reply["error"])
    return reply["result"]


def get_state() -> dict[str, Any]:
    """Stato del braccio: ``state``, ``commanded`` (giunti), ``pose`` (punta della pinza)."""
    return get("/state")["result"]


def wait_until_idle(timeout_s: float = 60.0) -> str:
    """Attende il completamento dell'azione asincrona finché lo stato esce da ``BUSY_STATES``."""
    deadline = time.monotonic() + timeout_s
    while (state := get_state()["state"]) in BUSY_STATES:
        if time.monotonic() > deadline:
            raise TimeoutError(f"il braccio è ancora in '{state}'")
        time.sleep(0.1)
    return state


def take_control(name: str) -> str:
    """``POST /control``: acquisisce il controllo esclusivo (G10) e restituisce il token di sessione."""
    pin = ""
    if get("/control")["pin_required"]:
        pin = os.environ.get("ARMAI_PIN") or getpass.getpass("PIN di controllo: ")
    return post("/control", {"pin": pin, "name": name})["token"]


def release_control(token: str) -> None:
    """``DELETE /control``: rilascia il controllo corrente."""
    request("DELETE", "/control", token=token)


@contextlib.contextmanager
def control(name: str) -> Iterator[str]:
    """Context manager per gestire il controllo in un blocco ``with``; su Ctrl+C invia STOP.

    Richiede che il braccio sia già nello stato ``ready`` (``05_power.py on``).
    """
    token = take_control(name)
    try:
        state = get_state()["state"]
        if state != "ready":
            raise SystemExit(f"il braccio è in '{state}', serve 'ready': prima 05_power.py on")
        yield token
    except KeyboardInterrupt:
        post("/stop")
        print("\nSTOP inviato")
    finally:
        with contextlib.suppress(ArmError):
            release_control(token)
