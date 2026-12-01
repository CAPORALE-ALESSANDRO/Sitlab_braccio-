"""Acquisizione e rilascio del controllo esclusivo (G10): un solo client alla volta invia comandi.

Nota: una nuova acquisizione revoca il controllo al titolare precedente, invalidandone il token.
Il controllo viene rilasciato automaticamente dopo 5 minuti di inattività.
"""

from armai_http import get, release_control, take_control

token = take_control("example04")  # POST /control {"pin": ..., "name": ...}
print("control:", get("/control"))  # holder = client_id corrente (il token non viene esposto)
print("token ricevuto, lunghezza", len(token))  # da inviare in "Authorization: Bearer <token>"
release_control(token)  # DELETE /control
print("control:", get("/control"))
