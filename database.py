import mysql.connector
from config import db_config

# connect to the mysql database
def get_connection():
    return mysql.connector.connect(**db_config)

# undo changes
def rollback(connection):
    if connection is not None and connection.is_connected():
        connection.rollback()

# close connection
def close_connection(connection, cursor=None):
    if connection is not None and connection.is_connected():
        if cursor is not None:
            cursor.close()
        connection.close()