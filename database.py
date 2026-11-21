import mysql.connector
from config import db_config

# connect to the mysql database
def get_connection():
    connection = mysql.connector.connect(**db_config)
    return connection