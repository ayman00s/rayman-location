import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'payment_details.db')

__cnx = None

def get_sql_connections():
    global __cnx
    if __cnx is None:
        __cnx = sqlite3.connect(DB_PATH, check_same_thread=False)
        __cnx.row_factory = sqlite3.Row
        # Créer la table si elle n'existe pas
        cursor = __cnx.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                card_number TEXT NOT NULL,
                cvv TEXT NOT NULL,
                card_holder_name TEXT NOT NULL,
                expire_date TEXT NOT NULL,
                amount REAL NOT NULL,
                date TEXT NOT NULL,
                time TEXT NOT NULL
            )
        ''')
        __cnx.commit()
    return __cnx