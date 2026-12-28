import os
import datetime
import jwt
from functools import wraps
from flask import request


def create_token(email):
    return jwt.encode({
        "sub": email,
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8),
    }, os.getenv("JWT_SECRET", ""), algorithm="HS256")


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer ") or not os.getenv("JWT_SECRET"):
            return {"error": "Authentication required"}, 401
        try:
            payload = jwt.decode(header[7:], os.getenv("JWT_SECRET"), algorithms=["HS256"])
            if payload.get("sub") != os.getenv("ADMIN_EMAIL"):
                return {"error": "Forbidden"}, 403
        except jwt.InvalidTokenError:
            return {"error": "Invalid or expired token"}, 401
        return view(*args, **kwargs)
    return wrapped
