import os
from dotenv import load_dotenv

# Load .env file. Use explicit path if needed, but relative should work for most cases.
# We will use an absolute path based on the current file's directory.
basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ALLOWED_USER_IDS_STR = os.getenv("ALLOWED_USER_IDS", "")
ALLOWED_USER_IDS = [int(x.strip()) for x in ALLOWED_USER_IDS_STR.split(",") if x.strip()]

# Wallet
WALLET_PRIVATE_KEY = os.getenv("WALLET_PRIVATE_KEY")
WALLET_ADDRESS = os.getenv("WALLET_ADDRESS")

# RPCs
RPCS = {
    "eth": os.getenv("RPC_ETH_MAINNET"),
    "sep": os.getenv("RPC_ETH_SEPOLIA"),
    "arb": os.getenv("RPC_ARB_MAINNET"),
    "base": os.getenv("RPC_BASE_MAINNET"),
}

# Network display names
NETWORK_NAMES = {
    "eth": "Ethereum Mainnet",
    "sep": "Sepolia Testnet",
    "arb": "Arbitrum Mainnet",
    "base": "Base Mainnet"
}

# API Keys
ETHERSCAN_API_KEY = os.getenv("ETHERSCAN_API_KEY")
ARBISCAN_API_KEY = os.getenv("ARBISCAN_API_KEY")
BASESCAN_API_KEY = os.getenv("BASESCAN_API_KEY")

def validate_config():
    missing = []
    if not TELEGRAM_BOT_TOKEN: missing.append("TELEGRAM_BOT_TOKEN")
    if not WALLET_PRIVATE_KEY: missing.append("WALLET_PRIVATE_KEY")
    if not WALLET_ADDRESS: missing.append("WALLET_ADDRESS")
    if not ETHERSCAN_API_KEY: missing.append("ETHERSCAN_API_KEY")

    if missing:
        raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
