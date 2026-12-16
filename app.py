"""Local Flask entry point. The original CLI still runs via main.py."""
import hmac
import os
import re
import secrets
from pathlib import Path

from flask import Flask, abort, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from embeddings import KeywordEmbeddings, SemanticEmbeddings
from models import User, db
from rag import RecipeRAG, answer
from recipes import load_recipes

BASE = Path(__file__).parent


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32),
        SQLALCHEMY_DATABASE_URI="sqlite:///cookbook.db",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("COOKBOOK_HTTPS") == "1",
        MAX_CONTENT_LENGTH=16 * 1024,
        COOKBOOK_PATH=os.getenv("COOKBOOK_PATH") or BASE / "data/good_and_cheap.json",
        SEMANTIC=os.getenv("COOKBOOK_SEMANTIC") == "1",
        GEMINI_MODEL=os.getenv("GEMINI_MODEL"),
        OPENROUTER_MODEL=os.getenv("OPENROUTER_MODEL", "").strip() or None,
    )
    if config:
        app.config.update(config)
    openrouter_model = app.config["OPENROUTER_MODEL"]
    gemini_model = app.config["GEMINI_MODEL"]
    if openrouter_model and not os.getenv("OPENROUTER_API_KEY", "").strip():
        raise ValueError("Set OPENROUTER_API_KEY before enabling OPENROUTER_MODEL.")
    if gemini_model and not openrouter_model and not os.getenv("GEMINI_API_KEY"):
        raise ValueError("Set GEMINI_API_KEY before enabling GEMINI_MODEL.")
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    with app.app_context():
        db.create_all()
    recipes = load_recipes(app.config["COOKBOOK_PATH"])
    semantic = app.config["SEMANTIC"]
    embedder = (SemanticEmbeddings("sentence-transformers/all-MiniLM-L6-v2")
                if semantic else KeywordEmbeddings())
    pipeline = RecipeRAG(recipes, embedder, 0.30 if semantic else 0.06)
    dummy_hash_user = User(username="_dummy")
    dummy_hash_user.set_password(secrets.token_urlsafe(24))

    def csrf():
        return session.setdefault("csrf_token", secrets.token_urlsafe(32))

    def csrf_is_valid():
        submitted = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
        stored = session.get("csrf_token")
        return bool(stored and submitted and hmac.compare_digest(
            stored.encode("utf-8"), submitted.encode("utf-8")
        ))

    def current_user():
        user_id = session.get("user_id")
        return db.session.get(User, user_id) if user_id else None

    @app.after_request
    def browser_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    def index():
        user = current_user()
        if not user:
            return redirect(url_for("login"))
        return render_template(
            "chat.html", user=user, csrf=csrf(), count=len(recipes),
            mode=("OpenRouter answers" if openrouter_model else
                  "Gemini answers" if gemini_model else "Local cookbook search"),
            prompts=[recipe["title"] for recipe in recipes[:3]],
        )

    @app.route("/register", methods=["GET", "POST"])
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user():
            return redirect(url_for("index"))
        registering = request.path.endswith("/register")
        error = ""
        if request.method == "POST":
            if not csrf_is_valid():
                abort(400, description="Refresh the page and try again.")
            username = request.form.get("username", "").strip().lower()
            password = request.form.get("password", "")
            if not re.fullmatch(r"[a-z0-9_]{3,32}", username) or len(password) > 128:
                error = "Use 3–32 letters, numbers or underscores for your username."
            elif registering and len(password) < 10:
                error = "Use a password with at least 10 characters."
            else:
                user = db.session.scalar(select(User).where(User.username == username))
                if registering:
                    if user:
                        error = "That username is already taken."
                    else:
                        user = User(username=username)
                        user.set_password(password)
                        db.session.add(user)
                        try:
                            db.session.commit()
                        except IntegrityError:
                            db.session.rollback()
                            error = "That username is already taken."
                elif not (user or dummy_hash_user).check_password(password) or user is None:
                    error = "Incorrect username or password."
                if not error:
                    session.clear()
                    session["user_id"] = user.id
                    csrf()
                    return redirect(url_for("index"))
        return render_template("auth.html", registering=registering, error=error, csrf=csrf())

    @app.post("/logout")
    def logout():
        if not csrf_is_valid():
            abort(400)
        session.clear()
        return redirect(url_for("login"))

    @app.post("/api/chat")
    def chat():
        if not current_user():
            return jsonify(error="Sign in to continue."), 401
        if not csrf_is_valid():
            return jsonify(error="Refresh the page and try again."), 400
        data = request.get_json(silent=True)
        question = data.get("question") if isinstance(data, dict) else None
        if not isinstance(question, str) or not 1 <= len(question.strip()) <= 500:
            return jsonify(error="Enter a question between 1 and 500 characters."), 400
        matches = pipeline.search(question.strip())
        if (openrouter_model or gemini_model) and matches:
            try:
                body = answer(question.strip(), matches, gemini_model,
                              openrouter_model=openrouter_model)
            except Exception:
                app.logger.warning("Remote recipe generation failed.")
                provider = "OpenRouter" if openrouter_model else "Gemini"
                return jsonify(error=f"{provider} could not answer. Check the configured model and key."), 502
        else:
            body = ("Here are the closest cookbook recipes. Check the ingredients before choosing."
                    if matches else answer(question.strip(), matches))
        return jsonify(answer=body, recipes=matches)

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False)
