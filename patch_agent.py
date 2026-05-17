import re

with open('nft-bot/agent.py', 'r') as f:
    content = f.read()

# Fix Nonce Issue
content = content.replace(
    "nonce = self.w3.eth.get_transaction_count(self.account.address)",
    "nonce = self.w3.eth.get_transaction_count(self.account.address, 'pending')"
)

# Fix Paid Mints & Gas Estimation
# Replace prepare_mint definition
old_prepare = """    async def prepare_mint(self, contract_address: str, amount: int = 1):
        try:
            contract = await self.get_contract(contract_address)
            mint_func = self.find_mint_function(contract)

            if not mint_func:
                return False, "Tidak ditemukan fungsi mint pada kontrak."

            # Here we would ideally determine the exact price from the contract (e.g., calling a `price()` or `cost()` function).
            # For simplicity, we assume free mint or that the user has provided a value if we supported value in the input.
            # We will default to 0 value (Free mint) for now and let estimate_gas fail if value is required.
            value_wei = 0

            gas_estimate = self.estimate_gas_for_mint(contract, mint_func, amount, value_wei)

            gas_price = self.w3.eth.gas_price
            total_gas_cost_wei = gas_estimate * gas_price
            total_cost_eth = float(self.w3.from_wei(total_gas_cost_wei + value_wei, 'ether'))

            current_balance = self.get_balance()

            if current_balance < total_cost_eth:
                return False, f"Saldo tidak cukup. Estimasi biaya: {total_cost_eth:.6f} ETH, Saldo: {current_balance:.6f} ETH"

            return True, {
                "contract_name": "Unknown NFT", # We could fetch name() if we wanted
                "func_name": mint_func.fn_name,
                "gas_estimate_eth": float(self.w3.from_wei(total_gas_cost_wei, 'ether')),
                "value_eth": float(self.w3.from_wei(value_wei, 'ether')),
                "total_cost_eth": total_cost_eth,
                "balance": current_balance,
                "gas_limit": gas_estimate,
                "gas_price": gas_price
            }

        except Exception as e:
            return False, str(e)"""

new_prepare = """    async def prepare_mint(self, contract_address: str, amount: int = 1, value_eth: float = 0.0):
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
            return False, str(e)"""

content = content.replace(old_prepare, new_prepare)

with open('nft-bot/agent.py', 'w') as f:
    f.write(content)
