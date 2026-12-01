"""Elenco del catalogo azioni esposto dal server: permessi, stati ammessi e parametri (JSON Schema)."""

from armai_http import get

for action in get("/actions"):
    schema = action["input_schema"]
    required = set(schema.get("required", []))
    params = [p + ("*" if p in required else "") for p in schema.get("properties", {})]
    allowed = ",".join(action["requires"]) or "any"
    print(f"{action['name']:<20} {action['access']:<8} [{allowed}]  {' '.join(params)}")
print("\n* = obbligatorio. access: read = lettura, control = richiede token, anyone = accesso libero")
