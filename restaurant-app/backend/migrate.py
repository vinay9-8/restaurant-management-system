"""Explicit additive migration; run by an authorized database operator, never at request time."""
from app.db import get_connection
from pathlib import Path
import argparse

def migrate():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        schema=(Path(__file__).resolve().parents[1]/"database/schema.sql").read_text()
        for statement in schema.split(";"):
            if statement.strip(): cursor.execute(statement)
        cursor.execute("SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='otp_codes'")
        if "attempts" not in {row["COLUMN_NAME"] for row in cursor.fetchall()}:
            cursor.execute("ALTER TABLE otp_codes ADD COLUMN attempts INT NOT NULL DEFAULT 0")
        for table,column,index in (("otp_codes","email","uq_otp_email"),("orders","razorpay_order_id","uq_razorpay_order"),("orders","payment_id","uq_razorpay_payment")):
            cursor.execute("SELECT INDEX_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s AND COLUMN_NAME=%s AND NON_UNIQUE=0",(table,column))
            if cursor.fetchone():
                cursor.fetchall()
                continue
            cursor.execute(f"SELECT COUNT(*) AS n FROM (SELECT {column} FROM {table} WHERE {column} IS NOT NULL GROUP BY {column} HAVING COUNT(*) > 1) AS duplicates")
            if cursor.fetchone()["n"]:
                raise RuntimeError(f"Duplicate {table}.{column}; stop and inspect manually (no rows deleted).")
            cursor.execute(f"ALTER TABLE {table} ADD UNIQUE INDEX {index} ({column})")
        connection.commit()
    finally:
        cursor.close()
        connection.close()

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true",help="Explicitly authorize additive schema changes")
    options=parser.parse_args()
    if not options.apply:
        parser.error("Use --apply only after checking the target database and taking a backup.")
    migrate()
    print("Additive schema migration complete.")
