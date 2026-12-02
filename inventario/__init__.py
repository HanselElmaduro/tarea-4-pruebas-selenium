import os
import secrets
from hmac import compare_digest

from flask import Flask, abort, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


DEMO_USER = "operador"
INVALID_LOGIN = "Usuario o contraseña incorrectos."


def create_app(demo_password=None):
    if demo_password is None:
        demo_password = os.getenv("INVENTARIO_DEMO_PASSWORD", "")
    if not 8 <= len(demo_password) <= 64:
        raise ValueError("Configura INVENTARIO_DEMO_PASSWORD con entre 8 y 64 caracteres.")
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("INVENTARIO_CLAVE_SESION") or secrets.token_hex(32),
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=4096,
    )
    password_hash = generate_password_hash(demo_password)

    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return session["csrf_token"]

    def verify_csrf():
        expected = session.get("csrf_token")
        supplied = request.form.get("csrf_token", "")
        if not expected or not compare_digest(expected.encode(), supplied.encode()):
            abort(400)

    @app.after_request
    def prevent_cached_pages(response):
        if request.endpoint in {"login", "index", "logout"}:
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    def index():
        if session.get("user") != DEMO_USER:
            return redirect(url_for("login"))
        return render_template("index.html", csrf_token=csrf_token())

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if session.get("user") == DEMO_USER:
            return redirect(url_for("index"))
        error = None
        if request.method == "POST":
            verify_csrf()
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            valid_password = 8 <= len(password) <= 64 and check_password_hash(password_hash, password)
            if username == DEMO_USER and valid_password:
                session.clear()
                session["user"] = DEMO_USER
                return redirect(url_for("index"), code=303)
            error = INVALID_LOGIN
        return render_template("login.html", error=error, csrf_token=csrf_token()), 401 if error else 200

    @app.post("/logout")
    def logout():
        verify_csrf()
        session.clear()
        return redirect(url_for("login"), code=303)

    return app
