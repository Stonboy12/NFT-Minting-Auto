from web3 import Web3
from web3.middleware import ExtraDataToPOAMiddleware

url = "https://eth-sepolia.g.alchemy.com/v2/f2uziCngJQWUM_DC7E-c7"
w3 = Web3(Web3.HTTPProvider(url))
print(f"Is connected: {w3.is_connected()}")
