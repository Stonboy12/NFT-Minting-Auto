# NFT Minting Bot

Bot Telegram untuk otomatis minting NFT di jaringan Ethereum, Sepolia, Arbitrum, dan Base.

## Cara Menjalankan di Lokal

1. Buka terminal dan masuk ke folder `nft-bot`.
2. Install semua library yang dibutuhkan:
   ```bash
   pip install -r requirements.txt
   ```
3. Edit file `.env` dan pastikan semua API Key (Telegram, Etherscan, dll) sudah diisi.
   - Untuk jaringan Arbitrum dan Base, pastikan `ARBISCAN_API_KEY` dan `BASESCAN_API_KEY` sudah diganti dengan key asli.
4. Jalankan bot:
   ```bash
   python3 bot.py
   ```

## Cara Menjalankan di VPS (Linux / Ubuntu)

1. SSH ke dalam VPS Anda.
2. Clone atau upload folder `nft-bot` ini ke VPS.
3. Install Python 3, pip, dan screen/tmux jika belum ada:
   ```bash
   sudo apt update
   sudo apt install python3 python3-pip python3-venv screen -y
   ```
4. Buat virtual environment dan aktifkan:
   ```bash
   cd nft-bot
   python3 -m venv venv
   source venv/bin/activate
   ```
5. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```
6. Edit file `.env` (gunakan `nano .env`).
7. Untuk menjalankan bot agar tetap hidup meski SSH ditutup, gunakan `screen` atau `tmux`. Contoh dengan `screen`:
   ```bash
   screen -S nftbot
   python3 bot.py
   ```
   Lalu tekan `Ctrl + A` kemudian `D` untuk keluar dari layar (detach).
   Untuk kembali melihat layar bot, ketik: `screen -r nftbot`.

Alternatif yang lebih baik adalah menggunakan `systemd` atau `pm2` untuk otomatis merestart bot jika terjadi error atau server reboot.
