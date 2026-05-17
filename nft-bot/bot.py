import logging
import asyncio
import time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
from config import TELEGRAM_BOT_TOKEN, ALLOWED_USER_IDS, NETWORK_NAMES, RPCS
from agent import Web3Agent
from db import log_mint, get_recent_mints

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# In-memory session data
# Format: { user_id: { "network": "arb", "mint_state": {}, "mints_this_min": 0, "last_mint_reset": timestamp } }
user_sessions = {}

def get_user_session(user_id):
    if user_id not in user_sessions:
        user_sessions[user_id] = {
            "network": None,
            "mint_state": None,
            "mints_this_min": 0,
            "last_mint_reset": time.time()
        }
    return user_sessions[user_id]

def is_allowed(update: Update) -> bool:
    user_id = update.effective_user.id
    if user_id not in ALLOWED_USER_IDS:
        logger.warning(f"Unauthorized access attempt by {user_id}")
        return False
    return True

async def check_rate_limit(user_id) -> bool:
    session = get_user_session(user_id)
    now = time.time()
    if now - session["last_mint_reset"] > 60:
        session["mints_this_min"] = 0
        session["last_mint_reset"] = now

    if session["mints_this_min"] >= 20:
        return False
    return True

def network_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("Ethereum Mainnet", callback_data='net_eth'),
            InlineKeyboardButton("Sepolia Testnet", callback_data='net_sep'),
        ],
        [
            InlineKeyboardButton("Arbitrum Mainnet", callback_data='net_arb'),
            InlineKeyboardButton("Base Mainnet", callback_data='net_base'),
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update):
        await update.message.reply_text("❌ Anda tidak diizinkan menggunakan bot ini.")
        return

    get_user_session(update.effective_user.id) # Initialize session

    welcome_message = (
        "👋 Selamat datang di NFT Minting Bot!\n"
        "Sebelum mulai, pilih jaringan yang ingin kamu gunakan:"
    )
    await update.message.reply_text(welcome_message, reply_markup=network_keyboard())

async def jaringan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update): return

    if context.args:
        net_code = context.args[0].lower()
        if net_code in NETWORK_NAMES:
            session = get_user_session(update.effective_user.id)
            session["network"] = net_code
            await update.message.reply_text(f"✅ Jaringan berhasil diganti ke: {NETWORK_NAMES[net_code]}")
        else:
            await update.message.reply_text(f"❌ Jaringan '{net_code}' tidak dikenal. Gunakan eth, sep, arb, atau base.")
    else:
        await update.message.reply_text("Pilih jaringan yang ingin digunakan:", reply_markup=network_keyboard())

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id
    if user_id not in ALLOWED_USER_IDS:
        return

    data = query.data

    if data.startswith('net_'):
        net_code = data.split('_')[1]
        session = get_user_session(user_id)
        session["network"] = net_code

        await query.edit_message_text(
            f"✅ Jaringan aktif: {NETWORK_NAMES[net_code]}\n"
            f"Semua perintah mint akan berjalan di jaringan ini.\n"
            f"Ketik /help untuk melihat daftar perintah."
        )

async def saldo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update): return

    if context.args:
        net_code = context.args[0].lower()
        if net_code in NETWORK_NAMES:
            try:
                agent = Web3Agent(net_code)
                balance = agent.get_balance()
                await update.message.reply_text(f"💰 Saldo {NETWORK_NAMES[net_code]}: {balance:.6f} ETH")
            except Exception as e:
                await update.message.reply_text(f"❌ Gagal mengambil saldo: {e}")
        else:
            await update.message.reply_text("❌ Jaringan tidak dikenal.")
    else:
        # Check all balances
        lines = ["💰 Saldo semua jaringan:"]
        msg = await update.message.reply_text("⏳ Mengambil saldo dari semua jaringan...")

        for net, name in NETWORK_NAMES.items():
            try:
                agent = Web3Agent(net)
                balance = agent.get_balance()
                lines.append(f"• {name} : {balance:.6f} ETH")
            except Exception:
                lines.append(f"• {name} : Gagal")

        await msg.edit_text("\n".join(lines))

async def mint(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update): return

    user_id = update.effective_user.id
    session = get_user_session(user_id)

    if not session["network"]:
        await update.message.reply_text("❌ Pilih jaringan terlebih dahulu dengan /jaringan atau /start")
        return

    if len(context.args) < 1:
        await update.message.reply_text("❌ Format salah. Gunakan: /mint <contract_address> [jumlah] [value_eth]")
        return

    contract_address = context.args[0]
    amount = int(context.args[1]) if len(context.args) > 1 else 1
    value_eth = float(context.args[2]) if len(context.args) > 2 else 0.0

    msg = await update.message.reply_text("🔍 Memproses permintaan mint...")

    agent = Web3Agent(session["network"])

    if not agent.is_connected():
         rpc_url = RPCS.get(session["network"], "Unknown")
         await msg.edit_text(f"❌ Gagal terhubung ke RPC jaringan {session['network']}. Pastikan URL RPC di file .env sudah benar. URL dimulai dengan: {rpc_url[:25]}...")
         return

    await msg.edit_text("🔍 Mengambil ABI dari Etherscan...")

    success, result = await agent.prepare_mint(contract_address, amount, value_eth)

    if not success:
        await msg.edit_text(f"❌ Gagal menyiapkan mint:\n{result}")
        return

    session["mint_state"] = {
        "contract_address": contract_address,
        "amount": amount,
        "tx_params": result,
        "active": True
    }

    value_str = f"\n💎 Value per mint: {value_eth} ETH" if value_eth > 0 else "\n💎 Value per mint: Gratis (Free Mint)"
    confirm_msg = (
        f"✅ Kontrak ditemukan: {result['contract_name']}\n"
        f"🔧 Fungsi mint: {result['func_name']}\n"
        f"⛓ Jaringan aktif: {NETWORK_NAMES[session['network']]}\n"
        f"⛽ Estimasi biaya gas per mint: {result['gas_estimate_eth']:.6f} ETH{value_str}\n"
        f"💵 Estimasi total biaya ({amount}x mint): {result['total_cost_eth']:.6f} ETH\n"
        f"💰 Saldo kamu: {result['balance']:.6f} ETH\n\n"
        f"Siap mint {amount}x NFT dari {contract_address}.\n"
        f"Ketik /ya untuk lanjut atau /tidak untuk membatalkan."
    )
    await msg.edit_text(confirm_msg)

async def ya(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update): return

    user_id = update.effective_user.id
    session = get_user_session(user_id)

    if not session.get("mint_state") or not session["mint_state"].get("active"):
        await update.message.reply_text("❌ Tidak ada proses mint yang tertunda.")
        return

    if not await check_rate_limit(user_id):
        await update.message.reply_text("❌ Batas tercapai, mohon tunggu beberapa saat.")
        return

    mint_state = session["mint_state"]
    amount = mint_state["amount"]
    contract = mint_state["contract_address"]
    network = session["network"]

    agent = Web3Agent(network)

    # Simple loop for multiple mints (sequentially).
    # For production, might need better nonce management for concurrent mints.
    for i in range(amount):
        if not session["mint_state"]["active"]: # Check if stopped
            await update.message.reply_text("🛑 Proses mint dihentikan.")
            break

        if not await check_rate_limit(user_id):
            await update.message.reply_text("❌ Batas tercapai di tengah proses, mohon tunggu beberapa saat.")
            break

        session["mints_this_min"] += 1

        msg = await update.message.reply_text(f"⏳ Mint {i+1}/{amount} sedang diproses...")

        success, tx_hash_or_error = await agent.execute_mint(contract, 1, mint_state["tx_params"])

        if success:
            explorer_url = f"https://etherscan.io/tx/{tx_hash_or_error}" # Fallback
            if network == 'sep': explorer_url = f"https://sepolia.etherscan.io/tx/{tx_hash_or_error}"
            elif network == 'arb': explorer_url = f"https://arbiscan.io/tx/{tx_hash_or_error}"
            elif network == 'base': explorer_url = f"https://basescan.org/tx/{tx_hash_or_error}"

            await msg.edit_text(f"✅ Mint {i+1}/{amount} sukses! TX: {explorer_url}")
            log_mint(NETWORK_NAMES[network], contract, 1, tx_hash_or_error, "Success")
        else:
            await msg.edit_text(f"❌ Mint {i+1}/{amount} gagal: {tx_hash_or_error}")
            log_mint(NETWORK_NAMES[network], contract, 1, "-", f"Failed: {tx_hash_or_error}")

    if session["mint_state"]["active"]:
        await update.message.reply_text(f"🎉 Selesai! Proses mint selesai.")

    session["mint_state"] = None

async def tidak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update): return
    user_id = update.effective_user.id
    session = get_user_session(user_id)

    if session.get("mint_state") and session["mint_state"].get("active"):
        session["mint_state"] = None
        await update.message.reply_text("✅ Proses mint dibatalkan.")
    else:
        await update.message.reply_text("❌ Tidak ada proses mint yang tertunda.")

async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update): return
    user_id = update.effective_user.id
    session = get_user_session(user_id)

    if session.get("mint_state") and session["mint_state"].get("active"):
        session["mint_state"]["active"] = False
        await update.message.reply_text("🛑 Menghentikan proses mint...")
    else:
        await update.message.reply_text("❌ Tidak ada proses mint yang sedang berjalan.")

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update): return

    mints = get_recent_mints(5)
    if not mints:
        await update.message.reply_text("Belum ada riwayat mint.")
        return

    lines = ["📜 Riwayat 5 Mint Terakhir:"]
    for i, m in enumerate(mints):
        short_tx = m['tx_hash'][:10] + "..." if len(m['tx_hash']) > 10 else m['tx_hash']
        lines.append(f"{i+1}. {m['network']} | {m['amount']}x | {m['status']} | {short_tx}")

    await update.message.reply_text("\n".join(lines))

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update): return
    help_text = (
        "🤖 **Bantuan NFT Minting Bot**\n\n"
        "/start - Mulai bot & pilih jaringan\n"
        "/jaringan <chain> - Ganti jaringan aktif (eth, sep, arb, base)\n"
        "/saldo <chain> - Cek saldo (kosongkan chain untuk cek semua)\n"
        "/mint <contract> <jumlah> - Mint NFT dari kontrak\n"
        "/status - Lihat 5 riwayat mint terakhir\n"
        "/stop - Hentikan mint yang sedang berjalan\n"
        "/help - Tampilkan pesan ini"
    )
    await update.message.reply_text(help_text, parse_mode='Markdown')

def main():
    application = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("jaringan", jaringan))
    application.add_handler(CommandHandler("saldo", saldo))
    application.add_handler(CommandHandler("mint", mint))
    application.add_handler(CommandHandler("ya", ya))
    application.add_handler(CommandHandler("tidak", tidak))
    application.add_handler(CommandHandler("stop", stop))
    application.add_handler(CommandHandler("status", status))
    application.add_handler(CommandHandler("help", help_cmd))
    application.add_handler(CallbackQueryHandler(button_callback))

    application.run_polling()

if __name__ == '__main__':
    from db import init_db
    init_db()
    main()
