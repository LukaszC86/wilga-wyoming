"""Docker HEALTHCHECK: exit 0 if the server answers `describe` with voices."""

from __future__ import annotations

import asyncio
import os
import sys

from wyoming.client import AsyncClient
from wyoming.info import Describe, Info


async def check(uri: str) -> bool:
    async with AsyncClient.from_uri(uri) as client:
        await client.write_event(Describe().event())
        while True:
            event = await asyncio.wait_for(client.read_event(), timeout=5)
            if event is None:
                return False
            if Info.is_type(event.type):
                info = Info.from_event(event)
                return bool(info.tts and info.tts[0].voices)


def main() -> None:
    uri = os.environ.get("WILGA_URI", "tcp://0.0.0.0:10200").replace("0.0.0.0", "127.0.0.1")
    try:
        ok = asyncio.run(asyncio.wait_for(check(uri), timeout=10))
    except Exception:  # noqa: BLE001
        ok = False
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
