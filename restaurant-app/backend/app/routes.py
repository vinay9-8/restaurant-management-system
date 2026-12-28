import os
import bcrypt
import hashlib
import hmac
import secrets
import ssl
import re
from decimal import Decimal
from mysql.connector import Error as MySQLError
import smtplib
import datetime
from email.message import EmailMessage
from flask import Blueprint, request, jsonify
from .db import fetch_all, execute, transaction
from .auth import create_token, admin_required, jwt_secret

api = Blueprint("api", __name__)


@api.errorhandler(RuntimeError)
def configuration_error(error):
    return jsonify(error="Service is not configured or unavailable"), 503


@api.errorhandler(MySQLError)
def database_error(error):
    return jsonify(error="Database operation failed"), 503


@api.get("/health")
def health():
    fetch_all("SELECT 1 AS ok")
    return {"status":"ok", "payment_mode":"test", "database":"connected"}


@api.get("/menu")
def menu():
    items = fetch_all("SELECT id, name, description, price, category, image_url, badge, available, is_special FROM menu_items WHERE available = 1 ORDER BY id")
    return jsonify(items=items)


@api.get("/gallery")
def gallery():
    return jsonify(items=fetch_all("SELECT id,image_url,caption FROM gallery_items ORDER BY sort_order,id"))


@api.get("/settings")
def settings_public():
    rows = fetch_all("SELECT name,phone,email,address,opening_hours,map_coordinates,promotion_text FROM restaurant_settings WHERE id=1")
    return jsonify(rows[0] if rows else {})


@api.get("/reviews")
def public_reviews():
    return jsonify(items=fetch_all("SELECT id,name,rating,comment FROM reviews WHERE status='Approved' ORDER BY created_at DESC"))


@api.post("/messages")
def create_message():
    data = request.get_json(silent=True) or {}
    if not bounded_text(data.get("name"),120) or not email_address(data.get("email")) or not bounded_text(data.get("message"),3000) or not isinstance(data.get("subject",""),str) or len(data.get("subject",""))>255:
        return {"error":"Name, email and message are required"},400
    execute("INSERT INTO messages (name,email,subject,message,status) VALUES (%s,%s,%s,%s,'Unread')",
            (data["name"],data["email"],data.get("subject",""),data["message"]))
    return {"message":"Message sent"},201


@api.post("/reviews")
def create_review():
    data = request.get_json(silent=True) or {}
    if not bounded_text(data.get("name"),120) or str(data.get("rating")) not in ("1","2","3","4","5") or not bounded_text(data.get("comment"),3000):
        return {"error":"Name, rating and comment are required"},400
    execute("INSERT INTO reviews (name,rating,comment,status) VALUES (%s,%s,%s,'Pending')",
            (data["name"],data["rating"],data["comment"]))
    return {"message":"Review submitted for moderation"},201


@api.post("/reservations")
def reservation():
    data = request.get_json(silent=True) or {}
    required = ("name", "email", "phone", "date", "time_slot", "guests")
    if (not bounded_text(data.get("name"),120) or not email_address(data.get("email"))
        or not bounded_text(data.get("phone"),30) or data.get("time_slot") not in
        ("12:00 PM","1:00 PM","2:00 PM","3:00 PM","4:00 PM","5:00 PM","6:00 PM","7:00 PM","8:00 PM","9:00 PM")
        or not isinstance(data.get("requests",""),str) or len(data.get("requests",""))>2000):
        return {"error":"Valid reservation details required"},400
    try:
        guests = int(data.get("guests"))
        date = datetime.date.fromisoformat(data.get("date"))
        if not 1 <= guests <= 20 or date < datetime.date.today():
            raise ValueError()
    except (ValueError,TypeError):
        return {"error":"Valid date and guest count required"},400
    if fetch_all("SELECT id FROM blocked_slots WHERE blocked_date=%s AND (time_slot IS NULL OR time_slot='' OR time_slot=%s)",(date,data["time_slot"])):
        return {"error":"This reservation slot is blocked"},409
    execute(
        "INSERT INTO reservations (customer_name,email,phone,reservation_date,time_slot,guests,special_requests,status) VALUES (%s,%s,%s,%s,%s,%s,%s,'Pending')",
        (data["name"], data["email"], data["phone"], date, data["time_slot"], guests, data.get("requests", "")),
    )
    return {"message": "Demo reservation submitted"}, 201


def razorpay_client():
    key_id = os.getenv("RAZORPAY_KEY_ID","")
    secret = os.getenv("RAZORPAY_KEY_SECRET","")
    if not key_id.startswith("rzp_test_") or not secret:
        raise RuntimeError("Razorpay test mode is not configured")
    import razorpay
    return key_id, secret, razorpay.Client(auth=(key_id, secret))

def email_address(value):
    return isinstance(value, str) and len(value) <= 255 and bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value))

def bounded_text(value, limit):
    return isinstance(value, str) and 0 < len(value.strip()) <= limit

@api.post("/orders")
def order():
    data = request.get_json(silent=True) or {}
    customer, items = data.get("customer"), data.get("items")
    if (not isinstance(customer, dict) or not bounded_text(customer.get("name"),120)
        or not email_address(customer.get("email")) or not bounded_text(customer.get("phone"),30)
        or not isinstance(items, list) or not 1 <= len(items) <= 30):
        return {"error":"Valid customer details and items are required"},400
    quantities = {}
    for item in items:
        if not isinstance(item,dict):
            return {"error":"Invalid item"},400
        item_id, quantity = item.get("id"),item.get("quantity")
        if type(item_id) is not int or type(quantity) is not int or item_id < 1 or not 1 <= quantity <= 20 or item_id in quantities:
            return {"error":"Invalid item or quantity"},400
        quantities[item_id] = quantity
    key_id, secret, client = razorpay_client()
    placeholders = ",".join(["%s"] * len(quantities))
    with transaction() as cursor:
        cursor.execute(f"SELECT id,price FROM menu_items WHERE available=1 AND id IN ({placeholders})", tuple(quantities))
        prices = {int(row["id"]): Decimal(str(row["price"])) for row in cursor.fetchall()}
        if prices.keys() != quantities.keys() or any(not price.is_finite() or price <= 0 for price in prices.values()):
            return {"error":"One or more menu items are unavailable"},400
        total = sum(prices[i] * quantity for i,quantity in quantities.items())
        if total <= 0 or total > 100000:
            return {"error":"Invalid order amount"},400
        cursor.execute("INSERT INTO orders (customer_name,customer_email,customer_phone,total_amount,status,payment_status) VALUES (%s,%s,%s,%s,'New','Pending')",
            (customer["name"].strip(),customer["email"],customer["phone"],total))
        order_id = cursor.lastrowid
        for item_id, quantity in quantities.items():
            cursor.execute("INSERT INTO order_items (order_id,menu_item_id,quantity,unit_price) VALUES (%s,%s,%s,%s)",
                (order_id,item_id,quantity,prices[item_id]))
        try:
            razorpay_order = client.order.create({"amount":int(total*100),"currency":"INR","receipt":f"order-{order_id}"})
        except Exception as exc:
            raise RuntimeError("Test payment provider unavailable") from exc
        cursor.execute("UPDATE orders SET razorpay_order_id=%s WHERE id=%s",(razorpay_order["id"],order_id))
    return {"order_id":order_id,"razorpay":{"id":razorpay_order["id"],"amount":int(total*100),"currency":"INR"},"key_id":key_id,"test_mode":True},201

@api.post("/payments/verify")
def payment_verify():
    data = request.get_json(silent=True) or {}
    provider_order = data.get("razorpay_order_id")
    payment_id = data.get("razorpay_payment_id")
    signature = data.get("razorpay_signature")
    if not all(bounded_text(v,100) for v in (provider_order,payment_id,signature)):
        return {"error":"Invalid payment data"},400
    key_id, secret, client = razorpay_client()
    rows = fetch_all("SELECT id,total_amount,payment_status,payment_id FROM orders WHERE razorpay_order_id=%s",(provider_order,))
    if not rows:
        return {"error":"Order not found"},404
    expected = hmac.new(secret.encode(),f"{provider_order}|{payment_id}".encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected,signature):
        return {"error":"Invalid payment signature"},400
    row = rows[0]
    if row["payment_status"] == "Paid":
        return ({"message":"Test payment verified"} if row["payment_id"] == payment_id else ({"error":"Payment already verified"},409))
    try:
        payment = client.payment.fetch(payment_id)
    except Exception as exc:
        raise RuntimeError("Test payment provider unavailable") from exc
    if (payment.get("order_id") != provider_order or payment.get("currency") != "INR"
        or payment.get("amount") != int(Decimal(str(row["total_amount"])) * 100)
        or payment.get("status") != "captured"):
        return {"error":"Test payment is not captured for this order"},409
    execute("UPDATE orders SET payment_status='Paid',payment_id=%s WHERE id=%s AND payment_status='Pending'",(payment_id,row["id"]))
    return {"message":"Test payment verified"}

@api.post("/admin/login")
def admin_login():
    data = request.get_json(silent=True) or {}
    email,password = data.get("email"),data.get("password")
    stored = os.getenv("ADMIN_PASSWORD_HASH","")
    if not stored.startswith(("$2a$","$2b$","$2y$")) or not os.getenv("ADMIN_EMAIL"):
        raise RuntimeError("Admin authentication is not configured")
    jwt_secret()
    if not isinstance(email,str) or not isinstance(password,str) or len(password.encode()) > 72:
        return {"error":"Invalid credentials"},401
    try:
        valid = bcrypt.checkpw(password.encode(),stored.encode())
    except ValueError:
        raise RuntimeError("Admin authentication is not configured")
    if not valid or email != os.getenv("ADMIN_EMAIL"):
        return {"error":"Invalid credentials"},401
    return {"token":create_token(email)}

@api.get("/admin/dashboard")
@admin_required
def dashboard():
    overview = {
        "bookings_today": fetch_all("SELECT COUNT(*) AS value FROM reservations WHERE reservation_date = CURDATE()")[0]["value"],
        "pending_orders": fetch_all("SELECT COUNT(*) AS value FROM orders WHERE status IN ('New','Preparing')")[0]["value"],
        "active_tables": fetch_all("SELECT COUNT(*) AS value FROM restaurant_tables WHERE status = 'Occupied'")[0]["value"],
        "total_revenue": fetch_all("SELECT COALESCE(SUM(total_amount),0) AS value FROM orders WHERE payment_status = 'Paid'")[0]["value"],
    }
    reports = {
        "popular_dishes": fetch_all("SELECT m.name, SUM(oi.quantity) AS quantity FROM order_items oi JOIN menu_items m ON m.id=oi.menu_item_id GROUP BY m.id,m.name ORDER BY quantity DESC LIMIT 5"),
        "peak_hours": fetch_all("SELECT time_slot, COUNT(*) AS bookings FROM reservations GROUP BY time_slot ORDER BY bookings DESC LIMIT 5"),
        "daily_sales": fetch_all("SELECT DATE(created_at) AS period,SUM(total_amount) AS sales FROM orders WHERE payment_status='Paid' GROUP BY DATE(created_at) ORDER BY period DESC LIMIT 30"),
        "weekly_sales": fetch_all("SELECT YEARWEEK(created_at) AS period,SUM(total_amount) AS sales FROM orders WHERE payment_status='Paid' GROUP BY YEARWEEK(created_at) ORDER BY period DESC LIMIT 12"),
        "monthly_sales": fetch_all("SELECT DATE_FORMAT(created_at,'%%Y-%%m') AS period,SUM(total_amount) AS sales FROM orders WHERE payment_status='Paid' GROUP BY DATE_FORMAT(created_at,'%%Y-%%m') ORDER BY period DESC LIMIT 12"),
    }
    return {"overview": overview, "reports": reports}


def collection(table):
    allowed = {"menu_items","reservations","orders","messages","reviews","gallery_items","blocked_slots","restaurant_settings"}
    if table not in allowed:
        return {"error": "Unknown resource"}, 404
    return jsonify(fetch_all(f"SELECT * FROM {table} ORDER BY id DESC"))


@api.get("/admin/<table>")
@admin_required
def admin_collection(table):
    allowed = {"menu_items","reservations","orders","messages","reviews","gallery_items","blocked_slots","restaurant_settings"}
    if table not in allowed:
        return {"error": "Unknown resource"}, 404
    return jsonify(fetch_all(f"SELECT * FROM {table} ORDER BY id DESC"))


@api.post("/admin/menu_items")
@admin_required
def create_menu_item():
    data = request.get_json(silent=True) or {}
    required = ("name","price","category")
    if any(field not in data for field in required):
        return {"error": "Name, price and category are required"}, 400
    execute("INSERT INTO menu_items (name,description,price,category,image_url,badge,available,is_special) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            (data["name"],data.get("description",""),data["price"],data["category"],data.get("image_url"),data.get("badge"),bool(data.get("available",True)),bool(data.get("is_special",False))))
    return {"message":"Menu item created"},201


@api.put("/admin/menu_items/<int:item_id>")
@admin_required
def update_menu_item(item_id):
    data = request.get_json(silent=True) or {}
    execute("UPDATE menu_items SET name=%s,description=%s,price=%s,category=%s,image_url=%s,badge=%s,available=%s,is_special=%s WHERE id=%s",
            (data["name"],data.get("description",""),data["price"],data["category"],data.get("image_url"),data.get("badge"),bool(data.get("available",True)),bool(data.get("is_special",False)),item_id))
    return {"message":"Menu item updated"}


@api.delete("/admin/menu_items/<int:item_id>")
@admin_required
def delete_menu_item(item_id):
    execute("DELETE FROM menu_items WHERE id=%s",(item_id,))
    return {"message":"Menu item deleted"}


@api.put("/admin/reservations/<int:reservation_id>/status")
@admin_required
def reservation_status(reservation_id):
    status = (request.get_json(silent=True) or {}).get("status")
    if status not in ("Pending","Confirmed","Cancelled","Completed"):
        return {"error":"Invalid status"},400
    execute("UPDATE reservations SET status=%s WHERE id=%s",(status,reservation_id))
    return {"message":"Reservation status updated"}


@api.put("/admin/orders/<int:order_id>")
@admin_required
def order_status(order_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in ("New","Preparing","Ready","Delivered","Picked up"):
        return {"error":"Invalid status"},400
    execute("UPDATE orders SET status=%s WHERE id=%s",(status,order_id))
    return {"message":"Order updated"}


@api.put("/admin/messages/<int:message_id>/status")
@admin_required
def message_status(message_id):
    status = (request.get_json(silent=True) or {}).get("status")
    if status not in ("Unread","Read","Replied"):
        return {"error":"Invalid status"},400
    execute("UPDATE messages SET status=%s WHERE id=%s",(status,message_id))
    return {"message":"Message status updated"}


@api.delete("/admin/messages/<int:message_id>")
@admin_required
def delete_message(message_id):
    execute("DELETE FROM messages WHERE id=%s",(message_id,))
    return {"message":"Message deleted"}


@api.put("/admin/reviews/<int:review_id>/status")
@admin_required
def review_status(review_id):
    status = (request.get_json(silent=True) or {}).get("status")
    if status not in ("Pending","Approved","Hidden"):
        return {"error":"Invalid status"},400
    execute("UPDATE reviews SET status=%s WHERE id=%s",(status,review_id))
    return {"message":"Review status updated"}


@api.post("/admin/gallery_items")
@admin_required
def create_gallery_item():
    data=request.get_json(silent=True) or {}
    execute("INSERT INTO gallery_items (image_url,caption,sort_order) VALUES (%s,%s,%s)",
            (data.get("image_url"),data.get("caption",""),data.get("sort_order",0)))
    return {"message":"Gallery item created"},201


@api.delete("/admin/gallery_items/<int:item_id>")
@admin_required
def delete_gallery_item(item_id):
    execute("DELETE FROM gallery_items WHERE id=%s",(item_id,))
    return {"message":"Gallery item deleted"}


@api.put("/admin/gallery_items/<int:item_id>")
@admin_required
def update_gallery_item(item_id):
    data=request.get_json(silent=True) or {}
    execute("UPDATE gallery_items SET image_url=%s,caption=%s,sort_order=%s WHERE id=%s",
            (data.get("image_url"),data.get("caption",""),data.get("sort_order",0),item_id))
    return {"message":"Gallery item updated"}


@api.put("/admin/settings")
@admin_required
def settings():
    data=request.get_json(silent=True) or {}
    execute("INSERT INTO restaurant_settings (id,name,phone,email,address,opening_hours,map_coordinates,promotion_text) VALUES (1,%s,%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE name=VALUES(name),phone=VALUES(phone),email=VALUES(email),address=VALUES(address),opening_hours=VALUES(opening_hours),map_coordinates=VALUES(map_coordinates),promotion_text=VALUES(promotion_text)",
            (data.get("name",""),data.get("phone"),data.get("email"),data.get("address"),data.get("opening_hours"),data.get("map_coordinates"),data.get("promotion_text")))
    return {"message":"Settings updated"}


@api.post("/admin/blocked_slots")
@admin_required
def block_slot():
    data=request.get_json(silent=True) or {}
    execute("INSERT INTO blocked_slots (blocked_date,time_slot,reason) VALUES (%s,%s,%s)",
            (data.get("blocked_date"),data.get("time_slot"),data.get("reason")))
    return {"message":"Slot blocked"},201


def otp_digest(email, otp):
    return hmac.new(jwt_secret().encode(), f"otp:{email}:{otp}".encode(),hashlib.sha256).hexdigest()

@api.post("/otp/request")
def otp_request():
    data = request.get_json(silent=True) or {}
    if not email_address(data.get("email")):
        return {"error":"Valid email is required"},400
    email = data["email"].strip().lower()
    allowed = {v.strip().lower() for v in os.getenv("SMTP_TEST_RECIPIENTS","").split(",") if v.strip()}
    if email not in allowed:
        return {"error":"Email verification is limited to approved test recipients"},403
    required = ("SMTP_HOST","SMTP_USER","SMTP_PASSWORD","SMTP_FROM")
    if any(not os.getenv(name) for name in required):
        raise RuntimeError("SMTP is not configured")
    if os.getenv("SMTP_HOST") != "smtp.gmail.com":
        raise RuntimeError("Gmail SMTP is not configured")
    port = int(os.getenv("SMTP_PORT","587"))
    if port not in (465,587):
        raise RuntimeError("Secure SMTP port is required")
    otp = f"{secrets.randbelow(900000)+100000}"
    with transaction() as cursor:
        cursor.execute("SELECT TIMESTAMPDIFF(SECOND,created_at,UTC_TIMESTAMP()) AS age FROM otp_codes WHERE email=%s ORDER BY id DESC LIMIT 1 FOR UPDATE",(email,))
        row = cursor.fetchone()
        if row and row["age"] < 60:
            return {"error":"Wait one minute before requesting another code"},429
        cursor.execute("DELETE FROM otp_codes WHERE email=%s",(email,))
        cursor.execute("INSERT INTO otp_codes (email,otp_hash,expires_at) VALUES (%s,%s,DATE_ADD(UTC_TIMESTAMP(), INTERVAL 10 MINUTE))",(email,otp_digest(email,otp)))
    message = EmailMessage()
    message["Subject"] = "Spice Garden test verification code"
    message["From"] = os.getenv("SMTP_FROM")
    message["To"] = email
    message.set_content(f"Your verification code is {otp}. It expires in 10 minutes.")
    try:
        context = ssl.create_default_context()
        connection = smtplib.SMTP_SSL("smtp.gmail.com",port,timeout=10,context=context) if port == 465 else smtplib.SMTP("smtp.gmail.com",port,timeout=10)
        with connection as smtp:
            if port == 587:
                smtp.starttls(context=context)
            smtp.login(os.environ["SMTP_USER"],os.environ["SMTP_PASSWORD"])
            smtp.send_message(message)
    except (OSError,smtplib.SMTPException) as exc:
        raise RuntimeError("Email delivery unavailable") from exc
    return {"message":"OTP sent"}

@api.post("/otp/verify")
def otp_verify():
    data = request.get_json(silent=True) or {}
    if not email_address(data.get("email")) or not isinstance(data.get("otp"),str) or not re.fullmatch(r"[0-9]{6}",data["otp"]):
        return {"error":"Valid email and six-digit OTP are required"},400
    email = data["email"].strip().lower()
    with transaction() as cursor:
        cursor.execute("SELECT otp_hash,(expires_at > UTC_TIMESTAMP()) AS active,used FROM otp_codes WHERE email=%s ORDER BY id DESC LIMIT 1 FOR UPDATE",(email,))
        row = cursor.fetchone()
        if not row or row["used"] or not row["active"]:
            return {"error":"OTP is invalid or expired"},400
        if not hmac.compare_digest(row["otp_hash"],otp_digest(email,data["otp"])):
            cursor.execute("UPDATE otp_codes SET used=1 WHERE email=%s",(email,))
            return {"error":"OTP is invalid"},400
        cursor.execute("UPDATE otp_codes SET used=1 WHERE email=%s",(email,))
        return {"message":"OTP verified"}
