from functools import wraps
from flask import session, redirect
from .db import db

def admin_access(f):
    @wraps(f)
    def wrapper(*args, **kwargs):

        # Tem sessão ativa?
        if not session.get("auth"):
            return redirect("/login")

        email = session.get("user")
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT isAdmin FROM usuario WHERE email=%s", (email,))
        user = cursor.fetchone()
        cursor.close()

        # Usuário existe e é admin?
        if not user or user["isAdmin"] == 0:
            return redirect("/login")

        return f(*args, **kwargs)

    return wrapper
