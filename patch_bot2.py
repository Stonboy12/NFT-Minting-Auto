import re

with open('nft-bot/bot.py', 'r') as f:
    content = f.read()

# Debug RPC Connection info in bot.py
old_mint = """    if not agent.is_connected():
         await msg.edit_text("❌ Gagal terhubung ke RPC jaringan.")
         return"""

new_mint = """    if not agent.is_connected():
         rpc_url = RPCS.get(session["network"], "Unknown")
         await msg.edit_text(f"❌ Gagal terhubung ke RPC jaringan {session['network']}. Cek URL RPC Anda di .env. URL: {rpc_url[:25]}...")
         return"""

content = content.replace(old_mint, new_mint)
# Need to import RPCS in bot.py for debugging
content = content.replace("from config import TELEGRAM_BOT_TOKEN, ALLOWED_USER_IDS, NETWORK_NAMES", "from config import TELEGRAM_BOT_TOKEN, ALLOWED_USER_IDS, NETWORK_NAMES, RPCS")

with open('nft-bot/bot.py', 'w') as f:
    f.write(content)
