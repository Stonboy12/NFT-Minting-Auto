import sqlite3
import os

DB_FILE = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'nft_bot.db')

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS mint_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            network TEXT,
            contract_address TEXT,
            amount INTEGER,
            tx_hash TEXT,
            status TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def log_mint(network, contract_address, amount, tx_hash, status):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO mint_history (network, contract_address, amount, tx_hash, status)
        VALUES (?, ?, ?, ?, ?)
    ''', (network, contract_address, amount, tx_hash, status))
    conn.commit()
    conn.close()

def get_recent_mints(limit=5):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT network, contract_address, amount, tx_hash, status, timestamp
        FROM mint_history
        ORDER BY timestamp DESC
        LIMIT ?
    ''', (limit,))
    rows = cursor.fetchall()
    conn.close()

    results = []
    for row in rows:
        results.append({
            "network": row[0],
            "contract_address": row[1],
            "amount": row[2],
            "tx_hash": row[3],
            "status": row[4],
            "timestamp": row[5]
        })
    return results

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
