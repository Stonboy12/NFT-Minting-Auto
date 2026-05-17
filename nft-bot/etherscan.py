import aiohttp
from config import ETHERSCAN_API_KEY, ARBISCAN_API_KEY, BASESCAN_API_KEY

EXPLORER_APIS = {
    "eth": {
        "url": "https://api.etherscan.io/api",
        "key": ETHERSCAN_API_KEY,
        "name": "Etherscan"
    },
    "sep": {
        "url": "https://api-sepolia.etherscan.io/api",
        "key": ETHERSCAN_API_KEY,
        "name": "Etherscan (Sepolia)"
    },
    "arb": {
        "url": "https://api.arbiscan.io/api",
        "key": ARBISCAN_API_KEY,
        "name": "Arbiscan"
    },
    "base": {
        "url": "https://api.basescan.org/api",
        "key": BASESCAN_API_KEY,
        "name": "Basescan"
    }
}

async def fetch_abi(network: str, contract_address: str) -> str:
    """
    Fetches the ABI of a contract from the respective block explorer API.
    """
    if network not in EXPLORER_APIS:
        raise ValueError(f"Network {network} not supported for ABI fetching.")

    explorer = EXPLORER_APIS[network]
    api_url = explorer["url"]
    api_key = explorer["key"]

    if not api_key or api_key == "YOUR_ARBISCAN_API_KEY_HERE" or api_key == "YOUR_BASESCAN_API_KEY_HERE":
        raise ValueError(f"API Key for {explorer['name']} is missing or invalid in .env")

    params = {
        "module": "contract",
        "action": "getabi",
        "address": contract_address,
        "apikey": api_key
    }

    async with aiohttp.ClientSession() as session:
        async with session.get(api_url, params=params) as response:
            if response.status != 200:
                raise Exception(f"Failed to connect to {explorer['name']}. Status: {response.status}")

            data = await response.json()

            if data["status"] != "1":
                raise Exception(f"Error from {explorer['name']}: {data.get('message', 'Unknown error')} - {data.get('result', '')}")

            return data["result"]
