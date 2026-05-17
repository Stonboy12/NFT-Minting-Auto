import re

with open('nft-bot/agent.py', 'r') as f:
    content = f.read()

# Web3 setup with timeout and POA middleware for Sepolia/L2s
old_init = """    def __init__(self, network: str):
        if network not in RPCS:
            raise ValueError(f"Unknown network: {network}")
        self.network = network
        self.w3 = Web3(Web3.HTTPProvider(RPCS[network]))
        self.account = self.w3.eth.account.from_key(WALLET_PRIVATE_KEY)"""

new_init = """    def __init__(self, network: str):
        if network not in RPCS:
            raise ValueError(f"Unknown network: {network}")
        self.network = network

        # Increase timeout for RPC connection
        provider = Web3.HTTPProvider(RPCS[network], request_kwargs={'timeout': 60})
        self.w3 = Web3(provider)

        # Inject POA middleware for testnets/L2s
        try:
            from web3.middleware import geth_poa_middleware
            self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
        except Exception as e:
            logger.warning(f"Failed to inject POA middleware: {e}")

        self.account = self.w3.eth.account.from_key(WALLET_PRIVATE_KEY)"""

content = content.replace(old_init, new_init)

with open('nft-bot/agent.py', 'w') as f:
    f.write(content)
