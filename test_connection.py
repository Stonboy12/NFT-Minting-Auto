import sys
import os
sys.path.append(os.path.abspath('./nft-bot'))
import asyncio
from agent import Web3Agent
from config import NETWORK_NAMES

async def test_connections():
    for net, name in NETWORK_NAMES.items():
        try:
            agent = Web3Agent(net)
            is_connected = agent.is_connected()
            print(f"{name} ({net}) Connected: {is_connected}")
        except Exception as e:
            print(f"{name} ({net}) Failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_connections())
