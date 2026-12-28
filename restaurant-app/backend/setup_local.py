"""Interactive local-only setup. Passwords are never echoed or written as plaintext admin credentials."""
import getpass
import os
from pathlib import Path
import secrets
import bcrypt

def hidden(label, optional=False):
    while True:
        value=getpass.getpass(label).strip()
        if value or optional:
            return value
        print("A value is required.")

def quoted(value):
    if "\n" in value or "\r" in value:
        raise ValueError("Multiline values are not accepted.")
    return "'" + value.replace("\\","\\\\").replace("'","\\'") + "'"

def main():
    path=Path(__file__).resolve().parent/".env"
    if path.exists():
        raise SystemExit(".env already exists. Back it up and edit it privately; no values overwritten.")
    print("Local-only setup. MySQL must listen on 127.0.0.1; no network changes are made.")
    user=input("Local MySQL username: ").strip()
    database=input("Existing local database name [spice_garden]: ").strip() or "spice_garden"
    if not user: raise SystemExit("MySQL username is required.")
    db_password=hidden("Local MySQL password: ")
    admin_email=input("Admin email: ").strip()
    if not admin_email or "@" not in admin_email: raise SystemExit("Valid admin email required.")
    admin_password=hidden("Choose a NEW admin password (at least 12 characters): ")
    if len(admin_password)<12 or len(admin_password.encode())>72:
        raise SystemExit("Choose a password between 12 characters and 72 UTF-8 bytes.")
    if getpass.getpass("Confirm admin password: ") != admin_password:
        raise SystemExit("Passwords do not match.")
    key_id=input("Razorpay TEST key ID (leave blank to disable checkout): ").strip()
    if key_id and not key_id.startswith("rzp_test_"):
        raise SystemExit("Only Razorpay TEST key IDs are accepted.")
    key_secret=hidden("Razorpay TEST key secret: ") if key_id else ""
    smtp_user=input("Gmail sending address (leave blank to disable emails): ").strip()
    smtp_password="".join(hidden("Gmail app password: ").split()) if smtp_user else ""
    recipients=input("Approved owned test recipient email (blank = disable sending): ").strip() if smtp_user else ""
    if "," in recipients:
        raise SystemExit("Supply one approved owned email address; do not supply third-party addresses.")
    config={
        "MYSQL_HOST":"127.0.0.1","MYSQL_PORT":"3306","MYSQL_USER":user,
        "MYSQL_PASSWORD":db_password,"MYSQL_DATABASE":database,"MYSQL_SSL_REQUIRED":"false","MYSQL_SSL_CA":"",
        "JWT_SECRET":secrets.token_urlsafe(48),"ADMIN_EMAIL":admin_email,
        "ADMIN_PASSWORD_HASH":bcrypt.hashpw(admin_password.encode(),bcrypt.gensalt()).decode(),
        "RAZORPAY_KEY_ID":key_id,"RAZORPAY_KEY_SECRET":key_secret,
        "SMTP_HOST":"smtp.gmail.com","SMTP_PORT":"587","SMTP_USER":smtp_user,
        "SMTP_PASSWORD":smtp_password,"SMTP_FROM":smtp_user,"SMTP_TEST_RECIPIENTS":recipients,
    }
    # O_EXCL prevents accidental overwrite. Windows uses the user's local profile ACL.
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as out:
        for key,value in config.items():
            out.write(f"{key}={quoted(value)}\n")
    print("Local backend/.env created. No credentials printed. Run check_schema.py first; this will never change the existing database.")
if __name__=="__main__":
    main()
