import re

with open('nft-bot/bot.py', 'r') as f:
    content = f.read()

# Modify bot.py mint command to accept value
old_mint = """    if len(context.args) < 1:
        await update.message.reply_text("❌ Format salah. Gunakan: /mint <contract_address> [jumlah]")
        return

    contract_address = context.args[0]
    amount = int(context.args[1]) if len(context.args) > 1 else 1

    msg = await update.message.reply_text("🔍 Memproses permintaan mint...")

    agent = Web3Agent(session["network"])

    if not agent.is_connected():
         await msg.edit_text("❌ Gagal terhubung ke RPC jaringan.")
         return

    await msg.edit_text("🔍 Mengambil ABI dari Etherscan...")

    success, result = await agent.prepare_mint(contract_address, amount)"""

new_mint = """    if len(context.args) < 1:
        await update.message.reply_text("❌ Format salah. Gunakan: /mint <contract_address> [jumlah] [value_eth]")
        return

    contract_address = context.args[0]
    amount = int(context.args[1]) if len(context.args) > 1 else 1
    value_eth = float(context.args[2]) if len(context.args) > 2 else 0.0

    msg = await update.message.reply_text("🔍 Memproses permintaan mint...")

    agent = Web3Agent(session["network"])

    if not agent.is_connected():
         await msg.edit_text("❌ Gagal terhubung ke RPC jaringan.")
         return

    await msg.edit_text("🔍 Mengambil ABI dari Etherscan...")

    success, result = await agent.prepare_mint(contract_address, amount, value_eth)"""

content = content.replace(old_mint, new_mint)

old_confirm = """    confirm_msg = (
        f"✅ Kontrak ditemukan: {result['contract_name']}\\n"
        f"🔧 Fungsi mint: {result['func_name']}\\n"
        f"⛓ Jaringan aktif: {NETWORK_NAMES[session['network']]}\\n"
        f"⛽ Estimasi biaya gas: {result['gas_estimate_eth']:.6f} ETH\\n"
        f"💰 Saldo kamu: {result['balance']:.6f} ETH\\n\\n"
        f"Siap mint {amount}x NFT dari {contract_address}.\\n"
        f"Ketik /ya untuk lanjut atau /tidak untuk membatalkan."
    )"""

new_confirm = """    value_str = f"\\n💎 Value per mint: {value_eth} ETH" if value_eth > 0 else "\\n💎 Value per mint: Gratis (Free Mint)"
    confirm_msg = (
        f"✅ Kontrak ditemukan: {result['contract_name']}\\n"
        f"🔧 Fungsi mint: {result['func_name']}\\n"
        f"⛓ Jaringan aktif: {NETWORK_NAMES[session['network']]}\\n"
        f"⛽ Estimasi biaya gas per mint: {result['gas_estimate_eth']:.6f} ETH{value_str}\\n"
        f"💵 Estimasi total biaya ({amount}x mint): {result['total_cost_eth']:.6f} ETH\\n"
        f"💰 Saldo kamu: {result['balance']:.6f} ETH\\n\\n"
        f"Siap mint {amount}x NFT dari {contract_address}.\\n"
        f"Ketik /ya untuk lanjut atau /tidak untuk membatalkan."
    )"""

content = content.replace(old_confirm, new_confirm)

with open('nft-bot/bot.py', 'w') as f:
    f.write(content)
