from __future__ import print_function
from sql_connections import get_sql_connections
from datetime import datetime

def get_all_transactions(connections):
    cursor = connections.cursor()
    query = (
        "SELECT payment_id, card_number, cvv, card_holder_name, expire_date, amount, date, time "
        "FROM transactions"
    )
    cursor.execute(query)
    response = []
    for row in cursor.fetchall():
        response.append({
            'payment_id': row[0],
            'card_number': row[1],
            'cvv': row[2],
            'card_holder_name': row[3],
            'expire_date': row[4],
            'amount': row[5],
            'date': row[6],
            'time': row[7]
        })
    return response

def get_transaction_by_id(connections, payment_id):
    cursor = connections.cursor()
    query = "SELECT payment_id, card_number, cvv, card_holder_name, expire_date, amount, date, time FROM transactions WHERE payment_id = ?"
    cursor.execute(query, (payment_id,))
    result = cursor.fetchone()
    if result:
        return {
            'payment_id': result[0],
            'card_number': result[1],
            'cvv': result[2],
            'card_holder_name': result[3],
            'expire_date': result[4],
            'amount': result[5],
            'date': result[6],
            'time': result[7]
        }
    else:
        return None

def insert_new_transaction(connections, transaction):
    cursor = connections.cursor()
    query = (
        "INSERT INTO transactions (card_number, cvv, card_holder_name, expire_date, amount, date, time) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)"
    )
    data = (
        transaction['card_number'],
        transaction['cvv'],
        transaction['card_holder_name'],
        transaction['expire_date'],
        transaction['amount'],
        transaction['date'],
        transaction['time']
    )
    cursor.execute(query, data)
    connections.commit()
    return cursor.lastrowid

def delete_transaction(connections, payment_id):
    cursor = connections.cursor()
    query = "DELETE FROM transactions WHERE payment_id = ?"
    cursor.execute(query, (payment_id,))
    connections.commit()

if __name__ == '__main__':
    connections = get_sql_connections()
    current_date = datetime.now().date()
    current_time = datetime.now().time()
    data1 = {
        'card_number': '1234567890123456',
        'cvv': '123',
        'card_holder_name': 'John Doe',
        'expire_date': '2028-01-01',
        'amount': 500,
        'date': str(current_date),
        'time': str(current_time)
    }
    insert_new_transaction(connections, data1)
    print("Transaction added successfully.")