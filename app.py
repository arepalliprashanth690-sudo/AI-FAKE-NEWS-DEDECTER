import ipaddress
import os
import sqlite3
import socket
from functools import wraps
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from utils.prediction import Predictor


app = Flask(__name__)
app.config.from_object(Config)
predictor = Predictor(app.config["MODEL_PATH"])
predictor.load()


def get_db():
    connection = sqlite3.connect(app.config["DATABASE"])
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    os.makedirs(os.path.dirname(app.config["DATABASE"]) or ".", exist_ok=True)
    connection = get_db()
    connection.executescript(open("database/schema.sql", encoding="utf-8").read())
    connection.commit()
    connection.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Administrator access required.", "danger")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)
    return wrapped


def current_user():
    if "user_id" not in session:
        return None
    connection = get_db()
    user = connection.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    connection.close()
    return user


def validate_url(url):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Enter a valid HTTP or HTTPS URL.")
    addresses = socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
    for address in addresses:
        ip = ipaddress.ip_address(address[4][0].split("%")[0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise ValueError("Private or local URLs are not allowed.")
    return url


def fetch_url_text(url):
    validate_url(url)
    response = requests.get(url, timeout=8, headers={"User-Agent": "AI-Fake-News-Detector/1.0"}, allow_redirects=False)
    response.raise_for_status()
    if "text/html" not in response.headers.get("Content-Type", "").lower():
        raise ValueError("Only HTML news pages are supported.")
    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    article = soup.find("article") or soup.find("main") or soup
    text = " ".join(article.stripped_strings)
    if len(text) < 80:
        raise ValueError("The page did not contain enough article text.")
    return text[:50000]


@app.context_processor
def inject_user():
    return {"user": current_user()}


@app.before_request
def ensure_database():
    if not os.path.exists(app.config["DATABASE"]):
        init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(name) < 2 or len(password) < 8 or "@" not in email:
            flash("Enter a valid name, email and a password of at least 8 characters.", "danger")
        else:
            connection = get_db()
            try:
                connection.execute(
                    "INSERT INTO users(full_name,email,password_hash) VALUES(?,?,?)",
                    (name, email, generate_password_hash(password)),
                )
                connection.commit()
                flash("Registration successful. Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("An account with this email already exists.", "danger")
            finally:
                connection.close()
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        connection = get_db()
        user = connection.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        connection.close()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["is_admin"] = bool(user["is_admin"])
            session.permanent = True
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    connection = get_db()
    history = connection.execute(
        "SELECT * FROM news_detection_history WHERE user_id=? ORDER BY detected_at DESC LIMIT 5",
        (session["user_id"],),
    ).fetchall()
    counts = connection.execute(
        "SELECT prediction, COUNT(*) count FROM news_detection_history WHERE user_id=? GROUP BY prediction",
        (session["user_id"],),
    ).fetchall()
    connection.close()
    return render_template("dashboard.html", history=history, counts=counts)


@app.route("/detect", methods=["GET", "POST"])
@login_required
def detect():
    if request.method == "POST":
        news_text = request.form.get("news_text", "").strip()
        source_url = request.form.get("source_url", "").strip()
        if source_url:
            try:
                news_text = fetch_url_text(source_url)
            except (requests.RequestException, ValueError) as error:
                flash(str(error), "danger")
                return render_template("detect.html")
        if len(news_text) < 80:
            flash("Please enter at least 80 characters of article text.", "danger")
            return render_template("detect.html")
        try:
            prediction, confidence, explanation = predictor.predict(news_text, app.config["UNCERTAIN_THRESHOLD"])
        except RuntimeError as error:
            flash(str(error), "danger")
            return render_template("detect.html")
        connection = get_db()
        cursor = connection.execute(
            "INSERT INTO news_detection_history(user_id,news_text,source_url,prediction,confidence,explanation) VALUES(?,?,?,?,?,?)",
            (session["user_id"], news_text, source_url or None, prediction, confidence, explanation),
        )
        connection.commit()
        detection_id = cursor.lastrowid
        connection.close()
        session["last_detection_id"] = detection_id
        return redirect(url_for("result", detection_id=detection_id))
    return render_template("detect.html")


@app.route("/result/<int:detection_id>")
@login_required
def result(detection_id):
    connection = get_db()
    detection = connection.execute(
        "SELECT * FROM news_detection_history WHERE id=? AND user_id=?", (detection_id, session["user_id"])
    ).fetchone()
    connection.close()
    if not detection:
        flash("Prediction not found.", "danger")
        return redirect(url_for("history"))
    return render_template("result.html", detection=detection)


@app.route("/history")
@login_required
def history():
    query = request.args.get("q", "").strip()
    connection = get_db()
    if query:
        rows = connection.execute(
            "SELECT * FROM news_detection_history WHERE user_id=? AND (news_text LIKE ? OR prediction LIKE ?) ORDER BY detected_at DESC",
            (session["user_id"], f"%{query}%", f"%{query}%"),
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT * FROM news_detection_history WHERE user_id=? ORDER BY detected_at DESC", (session["user_id"],)
        ).fetchall()
    connection.close()
    return render_template("history.html", history=rows, query=query)


@app.route("/history/clear", methods=["POST"])
@login_required
def clear_history():
    connection = get_db()
    connection.execute("DELETE FROM news_detection_history WHERE user_id=?", (session["user_id"],))
    connection.commit()
    connection.close()
    flash("Detection history cleared.", "success")
    return redirect(url_for("history"))


@app.route("/feedback", methods=["POST"])
@login_required
def feedback():
    rating = int(request.form.get("rating", "0"))
    comments = request.form.get("comments", "").strip()[:1000]
    if not 1 <= rating <= 5:
        flash("Select a rating from 1 to 5.", "danger")
        return redirect(url_for("dashboard"))
    connection = get_db()
    connection.execute(
        "INSERT INTO feedback(user_id,rating,comments) VALUES(?,?,?)",
        (session["user_id"], rating, comments),
    )
    connection.commit()
    connection.close()
    flash("Thank you for your feedback.", "success")
    return redirect(url_for("dashboard"))


@app.route("/api/predict", methods=["POST"])
@login_required
def api_predict():
    payload = request.get_json(silent=True) or {}
    text = str(payload.get("text", "")).strip()
    if len(text) < 80:
        return jsonify({"error": "At least 80 characters are required."}), 400
    try:
        prediction, confidence, explanation = predictor.predict(text, app.config["UNCERTAIN_THRESHOLD"])
    except RuntimeError as error:
        return jsonify({"error": str(error)}), 503
    return jsonify({"prediction": prediction, "confidence": round(confidence * 100, 2), "explanation": explanation})


@app.route("/admin")
@login_required
@admin_required
def admin():
    connection = get_db()
    users = connection.execute("SELECT id,full_name,email,is_admin,created_at FROM users ORDER BY created_at DESC").fetchall()
    detections = connection.execute(
        "SELECT prediction,COUNT(*) count FROM news_detection_history GROUP BY prediction"
    ).fetchall()
    feedback_rows = connection.execute("SELECT * FROM feedback ORDER BY created_at DESC").fetchall()
    connection.close()
    return render_template("admin.html", users=users, detections=detections, feedback=feedback_rows)


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        flash("Thank you. This academic demo stores feedback only when logged in.", "info")
    return render_template("contact.html")


@app.errorhandler(413)
def request_too_large(error):
    flash("Submitted content is too large.", "danger")
    return redirect(request.referrer or url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")

