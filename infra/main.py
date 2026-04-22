import asyncio
import websockets

from config import PORT
from handler import handler
from helpers import monitor_scaling


async def main():
    print(f"--- Infra Master sur {PORT} ---")
    async with websockets.serve(handler, "0.0.0.0", PORT):
        asyncio.create_task(monitor_scaling())
        await asyncio.get_running_loop().create_future()


if __name__ == "__main__":
    asyncio.run(main())
