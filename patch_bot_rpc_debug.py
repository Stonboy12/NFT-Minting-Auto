import re

with open('nft-bot/bot.py', 'r') as f:
    content = f.read()

# Make sure RPCS is imported
if 'from config import TELEGRAM_BOT_TOKEN, ALLOWED_USER_IDS, NETWORK_NAMES\n' in content:
    content = content.replace(
        'from config import TELEGRAM_BOT_TOKEN, ALLOWED_USER_IDS, NETWORK_NAMES',
        'from config import TELEGRAM_BOT_TOKEN, ALLOWED_USER_IDS, NETWORK_NAMES, RPCS'
    )

old_check = """    if not agent.is_connected():
         rpc_url = RPCS.get(session["network"], "Unknown")
         await msg.edit_text(f"❌ Gagal terhubung ke RPC jaringan {session['network']}. Cek URL RPC Anda di .env. URL: {rpc_url[:25]}...")
         return"""

new_check = """    if not agent.is_connected():
         rpc_url = RPCS.get(session["network"], "Unknown")
         await msg.edit_text(f"❌ Gagal terhubung ke RPC jaringan {session['network']}. Pastikan URL RPC di file .env sudah benar. URL dimulai dengan: {rpc_url[:25]}...")
         return"""

# Re-replace just to be sure we have the friendly error message
if old_check in content:
    content = content.replace(old_check, new_check)
else:
    # Original
    content = content.replace("""    if not agent.is_connected():
         await msg.edit_text("❌ Gagal terhubung ke RPC jaringan.")
         return""", new_check)

with open('nft-bot/bot.py', 'w') as f:
    f.write(content)
