"""Verifica la raggiungibilità del server e la titolarità del controllo (sola lettura, senza PIN)."""

from armai_http import BASE_URL, get

print("server:", BASE_URL)
print("health:", get("/health"))  # {"status": "ok", "protocol": 1}
print("control:", get("/control"))  # holder, pin_required, ...
