import os
import bcrypt
import hashlib
import hmac
import random
import smtplib
import datetime
from email.message import EmailMessage
from flask import Blueprint, request, jsonify
from .db import fetch_all, execute
from .auth import create_token, admin_required

api = Blueprint("api", __name__)


@api.errorhandler(RuntimeError)
def configuration_error(error):
    return jsonify(error=str(error)), 503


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
    if not all(data.get(field) for field in ("name","email","message")):
        return {"error":"Name, email and message are required"},400
    execute("INSERT INTO messages (name,email,subject,message,status) VALUES (%s,%s,%s,%s,'Unread')",
            (data["name"],data["email"],data.get("subject",""),data["message"]))
    return {"message":"Message sent"},201


@api.post("/reviews")
def create_review():
    data = request.get_json(silent=True) or {}
    if not all(data.get(field) for field in ("name","rating","comment")):
        return {"error":"Name, rating and comment are required"},400
    execute("INSERT INTO reviews (name,rating,comment,status) VALUES (%s,%s,%s,'Pending')",
            (data["name"],data["rating"],data["comment"]))
    return {"message":"Review submitted for moderation"},201


@api.post("/reservations")
def reservation():
    data = request.get_json(silent=True) or {}
    required = ("name", "email", "phone", "date", "time_slot", "guests")
    if any(not data.get(field) for field in required):
        return {"error": "All required reservation fields must be supplied"}, 400
    execute(
        "INSERT INTO reservations (customer_name,email,phone,reservation_date,time_slot,guests,special_requests,status) VALUES (%s,%s,%s,%s,%s,%s,%s,'Pending')",
        (data["name"], data["email"], data["phone"], data["date"], data["time_slot"], data["guests"], data.get("requests", "")),
    )
    return {"message": "Reservation submitted"}, 201


@api.post("/orders")
def order():
    data = request.get_json(silent=True) or {}
    customer, items = data.get("customer"), data.get("items")
    if not customer or not isinstance(items, list) or not items:
        return {"error": "Customer details and at least one item are required"}, 400
    key_id, key_secret = os.getenv("RAZORPAY_KEY_ID"), os.getenv("RAZORPAY_KEY_SECRET")
    if not key_id or not key_secret:
        return {"error": "Razorpay is not configured"}, 503
    total = sum(float(item["price"]) * int(item["quantity"]) for item in items)
    order_id = execute(
        "INSERT INTO orders (customer_name,customer_email,customer_phone,total_amount,status,payment_status) VALUES (%s,%s,%s,%s,'New','Pending')",
        (customer["name"], customer["email"], customer["phone"], total),
    )
    for item in items:
        execute(
            "INSERT INTO order_items (order_id,menu_item_id,quantity,unit_price) VALUES (%s,%s,%s,%s)",
            (order_id, item["id"], item["quantity"], item["price"]),
        )
    try:
        import razorpay
    except ModuleNotFoundError as error:
        return {"error": "Razorpay SDK is unavailable. Install setuptools and backend requirements."}, 503
    razorpay_order = razorpay.Client(auth=(key_id, key_secret)).order.create({
        "amount": int(round(total * 100)),
        "currency": "INR",
        "receipt": f"order-{order_id}",
    })
    execute("UPDATE orders SET razorpay_order_id=%s WHERE id=%s", (razorpay_order["id"], order_id))
    return {"order_id": order_id, "razorpay": razorpay_order, "key_id": key_id}


@api.post("/payments/verify")
def payment_verify():
    data = request.get_json(silent=True) or {}
    secret = os.getenv("RAZORPAY_KEY_SECRET")
    if not secret:
        return {"error": "Razorpay is not configured"}, 503
    message = f"{data.get('razorpay_order_id')}|{data.get('razorpay_payment_id')}"
    expected = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, data.get("razorpay_signature", "")):
        return {"error": "Invalid payment signature"}, 400
    execute("UPDATE orders SET payment_status='Paid',payment_id=%s WHERE razorpay_order_id=%s",
            (data["razorpay_payment_id"], data["razorpay_order_id"]))
    return {"message": "Payment verified"}


@api.post("/admin/login")
def admin_login():
    data = request.get_json(silent=True) or {}
    email, password = data.get("email"), data.get("password")
    stored = os.getenv("ADMIN_PASSWORD", "")
    if not email or not password or email != os.getenv("ADMIN_EMAIL") or not stored:
        return {"error": "Invalid credentials"}, 401
    try:
        valid = bcrypt.checkpw(password.encode(), stored.encode()) if stored.startswith("$2") else password == stored
    except ValueError:
        valid = False
    if not valid:
        return {"error": "Invalid credentials"}, 401
    if not os.getenv("JWT_SECRET"):
        return {"error": "JWT_SECRET is not configured"}, 503
    return {"token": create_token(email)}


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
    execute("UPDATE orders SET status=%s,payment_status=%s WHERE id=%s",
            (data.get("status","New"),data.get("payment_status","Pending"),order_id))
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


@api.post("/otp/request")
def otp_request():
    data = request.get_json(silent=True) or {}
    if not data.get("email"):
        return {"error": "Email is required"}, 400
    required = ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM")
    if any(not os.getenv(name) for name in required):
        return {"error": "SMTP is not configured"}, 503
    otp = f"{random.randint(100000, 999999)}"
    otp_hash = hashlib.sha256(otp.encode()).hexdigest()
    execute("DELETE FROM otp_codes WHERE email=%s", (data["email"],))
    execute("INSERT INTO otp_codes (email,otp_hash,expires_at) VALUES (%s,%s,%s)",
            (data["email"], otp_hash, datetime.datetime.utcnow() + datetime.timedelta(minutes=10)))
    message = EmailMessage()
    message["Subject"] = "Spice Garden verification code"
    message["From"] = os.getenv("SMTP_FROM")
    message["To"] = data["email"]
    message.set_content(f"Your verification code is {otp}. It expires in 10 minutes.")
    with smtplib.SMTP(os.getenv("SMTP_HOST"), int(os.getenv("SMTP_PORT"))) as smtp:
        smtp.starttls()
        smtp.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD"))
        smtp.send_message(message)
    return {"message": "OTP sent"}


@api.post("/otp/verify")
def otp_verify():
    data = request.get_json(silent=True) or {}
    if not data.get("email") or not data.get("otp"):
        return {"error": "Email and OTP are required"}, 400
    rows = fetch_all("SELECT otp_hash,expires_at,used FROM otp_codes WHERE email=%s", (data["email"],))
    if not rows or rows[0]["used"] or rows[0]["expires_at"] < datetime.datetime.utcnow():
        return {"error": "OTP is invalid or expired"}, 400
    if not hmac.compare_digest(rows[0]["otp_hash"], hashlib.sha256(str(data["otp"]).encode()).hexdigest()):
        return {"error": "OTP is invalid"}, 400
    execute("UPDATE otp_codes SET used=1 WHERE email=%s", (data["email"],))
    return {"message": "OTP verified"}
