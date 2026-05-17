import json
from web3 import Web3
from web3.exceptions import ContractLogicError
from config import RPCS, WALLET_ADDRESS, WALLET_PRIVATE_KEY
from etherscan import fetch_abi
import logging

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

MINT_FUNCTION_NAMES = ['mint', 'publicMint', 'claim', 'freeMint', 'safeMint']

class Web3Agent:
    def __init__(self, network: str):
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

        self.account = self.w3.eth.account.from_key(WALLET_PRIVATE_KEY)

    def is_connected(self) -> bool:
        return self.w3.is_connected()

    def get_balance(self) -> float:
        balance_wei = self.w3.eth.get_balance(self.account.address)
        return float(self.w3.from_wei(balance_wei, 'ether'))

    async def get_contract(self, contract_address: str):
        checksum_address = self.w3.to_checksum_address(contract_address)
        abi_str = await fetch_abi(self.network, checksum_address)
        abi = json.loads(abi_str)
        return self.w3.eth.contract(address=checksum_address, abi=abi)

    def find_mint_function(self, contract):
        for func in contract.all_functions():
            if func.fn_name in MINT_FUNCTION_NAMES:
                return func
        return None

    def estimate_gas_for_mint(self, contract, mint_func, amount: int, value_wei: int = 0):
        try:
            # Assumes the mint function takes 'amount' as the first parameter.
            # Real-world contracts might have different parameters (e.g. to, amount).
            # This is a basic implementation that works for common simple mints.
            if len(mint_func.abi['inputs']) == 1:
                 # Assume parameter is amount
                 gas_estimate = mint_func(amount).estimate_gas({'from': self.account.address, 'value': value_wei})
            elif len(mint_func.abi['inputs']) == 2:
                 # Assume parameters are (address to, uint amount)
                 gas_estimate = mint_func(self.account.address, amount).estimate_gas({'from': self.account.address, 'value': value_wei})
            elif len(mint_func.abi['inputs']) == 0:
                 # Assume no parameters (mints 1)
                 if amount > 1:
                     raise ValueError("Contract only supports minting 1 at a time (no amount parameter)")
                 gas_estimate = mint_func().estimate_gas({'from': self.account.address, 'value': value_wei})
            else:
                 raise ValueError("Unsupported mint function signature")

            return gas_estimate
        except ContractLogicError as e:
            logger.error(f"Contract logic error during gas estimation: {e}")
            raise ValueError(f"Contract execution would fail: {e}")
        except Exception as e:
            logger.error(f"Error estimating gas: {e}")
            raise ValueError(f"Could not estimate gas: {e}")

    async def prepare_mint(self, contract_address: str, amount: int = 1, value_eth: float = 0.0):
        try:
            contract = await self.get_contract(contract_address)
            mint_func = self.find_mint_function(contract)

            if not mint_func:
                return False, "Tidak ditemukan fungsi mint pada kontrak."

            value_wei = self.w3.to_wei(value_eth, 'ether')

            # Estimate gas for 1 mint operation since we send them sequentially
            gas_estimate = self.estimate_gas_for_mint(contract, mint_func, 1, value_wei)

            gas_price = self.w3.eth.gas_price
            total_gas_cost_wei = gas_estimate * gas_price

            # Calculate total cost for 'amount' of transactions
            total_cost_eth = float(self.w3.from_wei((total_gas_cost_wei + value_wei) * amount, 'ether'))

            current_balance = self.get_balance()

            if current_balance < total_cost_eth:
                return False, f"Saldo tidak cukup. Estimasi total biaya untuk {amount} mint: {total_cost_eth:.6f} ETH, Saldo: {current_balance:.6f} ETH"

            return True, {
                "contract_name": "Unknown NFT",
                "func_name": mint_func.fn_name,
                "gas_estimate_eth": float(self.w3.from_wei(total_gas_cost_wei, 'ether')),
                "value_eth": value_eth,
                "total_cost_eth": total_cost_eth,
                "balance": current_balance,
                "gas_limit": int(gas_estimate * 1.2), # Add 20% buffer to gas limit
                "gas_price": gas_price
            }

        except Exception as e:
            return False, str(e)

    async def execute_mint(self, contract_address: str, amount: int, tx_params: dict):
         try:
             contract = await self.get_contract(contract_address)
             mint_func = self.find_mint_function(contract)

             nonce = self.w3.eth.get_transaction_count(self.account.address, 'pending')

             tx = {
                 'nonce': nonce,
                 'from': self.account.address,
                 'value': self.w3.to_wei(tx_params['value_eth'], 'ether'),
                 'gas': tx_params['gas_limit'],
                 'gasPrice': tx_params['gas_price']
             }

             if len(mint_func.abi['inputs']) == 1:
                 built_tx = mint_func(amount).build_transaction(tx)
             elif len(mint_func.abi['inputs']) == 2:
                 built_tx = mint_func(self.account.address, amount).build_transaction(tx)
             else:
                 built_tx = mint_func().build_transaction(tx)

             signed_tx = self.w3.eth.account.sign_transaction(built_tx, private_key=WALLET_PRIVATE_KEY)
             tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)

             return True, tx_hash.hex()
         except Exception as e:
             return False, str(e)
