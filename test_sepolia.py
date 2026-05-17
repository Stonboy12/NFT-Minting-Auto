from web3 import Web3

url = "https://eth-sepolia.g.alchemy.com/v2/f2uziCngJQWUM_DC7E-c7"
w3 = Web3(Web3.HTTPProvider(url))
print("Sepolia connected:", w3.is_connected())
