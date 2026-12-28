import hashlib
import hmac
from decimal import Decimal
from contextlib import contextmanager
from unittest.mock import Mock
import bcrypt
import pytest
from app import create_app
from app import routes
from app.auth import create_token

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL","admin@example.invalid")
    monkeypatch.setenv("ADMIN_PASSWORD_HASH",bcrypt.hashpw(b"fictional-test-password",bcrypt.gensalt(rounds=4)).decode())
    monkeypatch.setenv("JWT_SECRET","test-"+("x"*40))
    app=create_app()
    app.testing=True
    return app.test_client()

def test_admin_requires_auth(client):
    assert client.get("/api/admin/orders").status_code==401
    assert client.get("/api/admin/orders",headers={"Authorization":"Bearer fake"}).status_code==401

def test_admin_login_and_collection(client,monkeypatch):
    monkeypatch.setattr(routes,"fetch_all",lambda *a:[{"id":1}])
    assert client.post("/api/admin/login",json={"email":"admin@example.invalid","password":"incorrect"}).status_code==401
    login=client.post("/api/admin/login",json={"email":"admin@example.invalid","password":"fictional-test-password"})
    assert login.status_code==200
    response=client.get("/api/admin/orders",headers={"Authorization":"Bearer "+login.json["token"]})
    assert response.json==[{"id":1}]

def test_plaintext_admin_refused(client,monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD_HASH","plaintext")
    assert client.post("/api/admin/login",json={"email":"admin@example.invalid","password":"plaintext"}).status_code==503

def test_weak_jwt_refused(client,monkeypatch):
    monkeypatch.setenv("JWT_SECRET","short")
    assert client.post("/api/admin/login",json={"email":"admin@example.invalid","password":"fictional-test-password"}).status_code==503

def test_menu_and_health(client,monkeypatch):
    monkeypatch.setattr(routes,"fetch_all",lambda *a:[{"id":1,"name":"Pizza","price":Decimal("249.00")}])
    assert client.get("/api/menu").json["items"][0]["price"]=="249.00"
    assert client.get("/api/health").json["database"]=="connected"

def test_live_key_rejected(client,monkeypatch):
    monkeypatch.setenv("RAZORPAY_KEY_ID","rzp_live_not_a_real_key")
    monkeypatch.setenv("RAZORPAY_KEY_SECRET","fake")
    assert client.post("/api/orders",json=order_body()).status_code==503

def order_body():
    return {"customer":{"name":"Test User","email":"test@example.invalid","phone":"0000000000"},
            "items":[{"id":1,"quantity":2,"price":0.01}]}

def mocked_cursor(monkeypatch,rows):
    cursor=Mock()
    cursor.fetchall.return_value=rows
    cursor.lastrowid=10
    @contextmanager
    def txn():
        yield cursor
    monkeypatch.setattr(routes,"transaction",txn)
    return cursor

def test_checkout_uses_db_price(client,monkeypatch):
    cur=mocked_cursor(monkeypatch,[{"id":1,"price":Decimal("249.00")}])
    provider=Mock()
    provider.order.create.return_value={"id":"order_mock"}
    monkeypatch.setattr(routes,"razorpay_client",lambda:("rzp_test_mock","mock-secret",provider))
    response=client.post("/api/orders",json=order_body())
    assert response.status_code==201
    assert response.json["razorpay"]["amount"]==49800
    assert response.json["test_mode"] is True
    provider.order.create.assert_called_once_with({"amount":49800,"currency":"INR","receipt":"order-10"})
    assert any(Decimal("249.00") in call.args[1] for call in cur.execute.call_args_list if len(call.args)>1)

def test_unavailable_item_refused(client,monkeypatch):
    mocked_cursor(monkeypatch,[])
    provider=Mock()
    monkeypatch.setattr(routes,"razorpay_client",lambda:("rzp_test_mock","mock-secret",provider))
    assert client.post("/api/orders",json=order_body()).status_code==400
    provider.order.create.assert_not_called()

def test_invalid_quantity(client):
    data=order_body()
    data["items"][0]["quantity"]=-1
    assert client.post("/api/orders",json=data).status_code==400

def test_payment_signature_capture_amount(client,monkeypatch):
    provider=Mock()
    provider.payment.fetch.return_value={"order_id":"order_mock","status":"captured","amount":49800,"currency":"INR"}
    monkeypatch.setattr(routes,"razorpay_client",lambda:("rzp_test_mock","mock-secret",provider))
    monkeypatch.setattr(routes,"fetch_all",lambda *a:[{"id":10,"total_amount":Decimal("498.00"),"payment_status":"Pending","payment_id":None}])
    update=Mock()
    monkeypatch.setattr(routes,"execute",update)
    payload={"razorpay_order_id":"order_mock","razorpay_payment_id":"pay_mock","razorpay_signature":"bad"}
    assert client.post("/api/payments/verify",json=payload).status_code==400
    payload["razorpay_signature"]=hmac.new(b"mock-secret",b"order_mock|pay_mock",hashlib.sha256).hexdigest()
    provider.payment.fetch.return_value["status"]="authorized"
    assert client.post("/api/payments/verify",json=payload).status_code==409
    provider.payment.fetch.return_value["status"]="captured"
    assert client.post("/api/payments/verify",json=payload).status_code==200
    update.assert_called_once()

def test_unapproved_email_denied(client,monkeypatch):
    monkeypatch.setenv("SMTP_TEST_RECIPIENTS","approved@example.invalid")
    send=Mock()
    monkeypatch.setattr(routes.smtplib,"SMTP",send)
    assert client.post("/api/otp/request",json={"email":"unknown@example.invalid"}).status_code==403
    send.assert_not_called()

def test_otp_mocked_smtp_and_attempts(client,monkeypatch):
    for name,value in {"SMTP_TEST_RECIPIENTS":"approved@example.invalid","SMTP_HOST":"smtp.gmail.com","SMTP_PORT":"587","SMTP_USER":"sender@example.invalid","SMTP_FROM":"sender@example.invalid","SMTP_PASSWORD":"mock"}.items():
        monkeypatch.setenv(name,value)
    cursor=mocked_cursor(monkeypatch,[])
    cursor.fetchone.return_value=None
    mail=Mock()
    smtp=Mock()
    smtp.__enter__=Mock(return_value=mail)
    smtp.__exit__=Mock(return_value=False)
    monkeypatch.setattr(routes.smtplib,"SMTP",Mock(return_value=smtp))
    monkeypatch.setattr(routes.secrets,"randbelow",lambda n:234567)
    response=client.post("/api/otp/request",json={"email":"approved@example.invalid"})
    assert response.status_code==200
    mail.starttls.assert_called_once()
    sent=mail.send_message.call_args.args[0]
    assert sent["To"]=="approved@example.invalid"
    assert "334567" in sent.get_content()
    assert "334567" not in str(cursor.execute.call_args_list)
    cursor.fetchone.return_value={"otp_hash":routes.otp_digest("approved@example.invalid","334567"),"active":1,"used":0,"attempts":0}
    assert client.post("/api/otp/verify",json={"email":"approved@example.invalid","otp":"111111"}).status_code==400
    assert "used=1" in cursor.execute.call_args.args[0]
    assert client.post("/api/otp/verify",json={"email":"approved@example.invalid","otp":"334567"}).status_code==200
    cursor.fetchone.return_value["used"]=1
    assert client.post("/api/otp/verify",json={"email":"approved@example.invalid","otp":"334567"}).status_code==400

def test_payment_status_admin_cannot_mark_paid(client,monkeypatch):
    sql=Mock()
    monkeypatch.setattr(routes,"execute",sql)
    token=create_token("admin@example.invalid")
    result=client.put("/api/admin/orders/10",json={"status":"Ready","payment_status":"Paid"},headers={"Authorization":"Bearer "+token})
    assert result.status_code==200
    assert "payment_status" not in sql.call_args.args[0]

def test_reservation_insert(client,monkeypatch):
    fake=Mock()
    monkeypatch.setattr(routes,"fetch_all",lambda *a:[])
    monkeypatch.setattr(routes,"execute",fake)
    result=client.post("/api/reservations",json={"name":"Test User","email":"test@example.invalid","phone":"0000","date":"2030-01-01","time_slot":"12:00 PM","guests":2})
    assert result.status_code==201
    fake.assert_called_once()

def test_schema_check_accepts_existing_schema():
    from check_schema import REQUIRED,missing_fields
    rows=[{"TABLE_NAME":table,"COLUMN_NAME":field} for table,fields in REQUIRED.items() for field in fields.split()]
    assert missing_fields(rows)=={}
    rows=[row for row in rows if row["COLUMN_NAME"]!="otp_hash"]
    assert missing_fields(rows)=={"otp_codes":["otp_hash"]}
