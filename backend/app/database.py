from contextlib import contextmanager
import pyodbc
import mysql.connector
import psycopg2
from app.config import settings


@contextmanager
def get_sqlserver_conn():
    conn = pyodbc.connect(settings.SQLSERVER_DSN)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def get_mysql_conn():
    conn = mysql.connector.connect(
        host=settings.MYSQL_HOST,
        user=settings.MYSQL_USER,
        password=settings.MYSQL_PASSWORD,
        database=settings.MYSQL_DB,
    )
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def get_postgres_conn():
    conn = psycopg2.connect(settings.POSTGRES_DSN)
    try:
        yield conn
    finally:
        conn.close()
