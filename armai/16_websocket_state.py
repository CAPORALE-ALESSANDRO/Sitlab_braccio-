"""Monitoraggio dello stato in tempo reale tramite WebSocket ``/api/v1/ws`` (frequenza 20 Hz).

Richiede il pacchetto ``websockets`` (incluso nell'ambiente del progetto via ``uv run python ...``,
oppure installabile con ``pip install websockets``). Avviare lo script in parallelo a un comando
di movimentazione per osservare l'aggiornamento continuo dello stato.
"""

import asyncio
import json
import os

import websockets

URL = os.environ.get("ARMAI_URL", "http://127.0.0.1:8000").replace("http", "ws", 1) + "/api/v1/ws"


async def main(seconds: float = 10.0) -> None:
    async with websockets.connect(URL) as ws:
        hello = json.loads(await ws.recv())
        print("hello:", hello["type"], "protocol", hello["protocol"])
        loop = asyncio.get_running_loop()
        end = loop.time() + seconds
        while loop.time() < end:
            msg = json.loads(await ws.recv())
            if msg["type"] == "state":
                status = msg["status"]
                pose = status["pose"] or {}
                print(f"\r{status['state']:<9} z={pose.get('z_mm', 0):6.1f} mm", end="")
        print()


asyncio.run(main())
