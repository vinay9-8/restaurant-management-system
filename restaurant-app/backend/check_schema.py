"""Read-only check of the existing database schema; no DDL or DML."""
from app.db import get_connection
import sys

REQUIRED = {
    "menu_items":"id name description price category image_url badge available is_special created_at",
    "reservations":"id customer_name email phone reservation_date time_slot guests special_requests status created_at",
    "restaurant_tables":"id table_name capacity status",
    "blocked_slots":"id blocked_date time_slot reason",
    "orders":"id customer_name customer_email customer_phone total_amount status payment_status razorpay_order_id payment_id created_at",
    "order_items":"id order_id menu_item_id quantity unit_price",
    "messages":"id name email subject message status created_at",
    "reviews":"id name rating comment status created_at",
    "gallery_items":"id image_url caption sort_order",
    "restaurant_settings":"id name phone email address opening_hours map_coordinates promotion_text",
    "otp_codes":"id email otp_hash expires_at used created_at",
}

def missing_fields(rows):
    actual={}
    for row in rows:
        actual.setdefault(row["TABLE_NAME"],set()).add(row["COLUMN_NAME"])
    return {table:sorted(set(fields.split())-actual.get(table,set())) for table,fields in REQUIRED.items()
            if set(fields.split())-actual.get(table,set())}

def main():
    connection=None
    try:
        connection=get_connection()
        cursor=connection.cursor(dictionary=True)
        cursor.execute("SELECT TABLE_NAME,COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE()")
        missing=missing_fields(cursor.fetchall())
        cursor.close()
    except Exception:
        print("Could not connect to the selected local MySQL database. Check the server and private .env values.",file=sys.stderr)
        return 1
    finally:
        if connection: connection.close()
    if missing:
        print("Database schema is missing required fields; no changes made.",file=sys.stderr)
        for table,fields in missing.items():
            print(f"{table}: {', '.join(fields)}")
        return 1
    print("Required tables and columns present. No schema or data changed.")
    return 0

if __name__=="__main__":
    sys.exit(main())
