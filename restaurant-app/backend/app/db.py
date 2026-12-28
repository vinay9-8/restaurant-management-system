import os
from contextlib import contextmanager
import mysql.connector

def get_connection():
    required = ("MYSQL_HOST", "MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_DATABASE")
    if any(not os.getenv(name) for name in required):
        raise RuntimeError("Database is not configured")
    remote = os.getenv("MYSQL_HOST") not in ("localhost", "127.0.0.1", "::1")
    tls = {}
    if remote or os.getenv("MYSQL_SSL_REQUIRED") == "true":
        tls = {"ssl_disabled": False, "ssl_verify_cert": True, "ssl_verify_identity": True}
        if os.getenv("MYSQL_SSL_CA"): tls["ssl_ca"] = os.environ["MYSQL_SSL_CA"]
    return mysql.connector.connect(host=os.environ["MYSQL_HOST"], port=int(os.getenv("MYSQL_PORT","3306")),
        user=os.environ["MYSQL_USER"], password=os.environ["MYSQL_PASSWORD"], database=os.environ["MYSQL_DATABASE"],
        connection_timeout=5, **tls)

@contextmanager
def transaction():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

def fetch_all(query, params=None):
    with transaction() as cursor:
        cursor.execute(query, params or ())
        return cursor.fetchall()

def execute(query, params=None):
    with transaction() as cursor:
        cursor.execute(query, params or ())
        return cursor.lastrowid
