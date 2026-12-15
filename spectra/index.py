import asyncio
import graph_engine
from corpus import load_docs


async def main():
    try:
        print(await graph_engine.build(load_docs()))
        if not await graph_engine.ready():
            raise RuntimeError("Index did not become ready")
    finally:
        await graph_engine.close()


if __name__ == "__main__":
    asyncio.run(main())
