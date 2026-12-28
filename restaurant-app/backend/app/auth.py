import os
import datetime
import jwt
from functools import wraps
from flask import request

def jwt_secret():
    key = os.environ.get("JWT_SECRET", "")
    if len(key) < 32 or key.startswith("replace-"):
        raise RuntimeError("Admin authentication is not configured")
    return key

def create_token(email):
    now = datetime.datetime.now(datetime.timezone.utc)
    return jwt.encode({
        "sub": email, "iat": now, "exp": now + datetime.timedelta(hours=2),
        "iss": "spice-garden", "aud": "spice-garden-admin", "role": "admin"
    }, jwt_secret(), algorithm="HS256")

def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return {"error": "Authentication required"}, 401
        try:
            payload = jwt.decode(header[7:], jwt_secret(), algorithms=["HS256"],
                issuer="spice-garden", audience="spice-garden-admin",
                options={"require": ["exp", "iat", "sub", "iss", "aud", "role"]})
            if payload["sub"] != os.environ.get("ADMIN_EMAIL") or payload["role"] != "admin":
                return {"error": "Forbidden"}, 403
        except jwt.InvalidTokenError:
            return {"error": "Invalid or expired token"}, 401
        return view(*args, **kwargs)
    return wrapped
