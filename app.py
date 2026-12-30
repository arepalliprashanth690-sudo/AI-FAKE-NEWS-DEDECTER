import ipaddress
import logging
import os
import socket
from functools import wraps
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from flask_cors import CORS
from werkzeug.exceptions import HTTPException
from bson import ObjectId
from pymongo import ASCENDING, DESCENDING, MongoClient
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from utils.prediction import Predictor


app = Flask(__name__)
app.config.from_object(Config)
logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
CORS(
    app,
    resources={r"/api/*": {"origins": app.config["ALLOWED_ORIGINS"]}},
    supports_credentials=True,
)
predictor = Predictor(app.config["MODEL_PATH"])
predictor.load()
mongo_client = None
mongo_db = None


def get_db():
    global mongo_client, mongo_db
    if not app.config["MONGODB_URI"]:
        raise RuntimeError("MONGODB_URI is not configured. Copy .env.example to .env and set it.")
    if mongo_db is None:
        if app.config.get("TESTING"):
            import mongomock
            mongo_client = mongomock.MongoClient()
        else:
            mongo_client = MongoClient(app.config["MONGODB_URI"], serverSelectionTimeoutMS=5000)
            mongo_client.admin.command("ping")
        mongo_db = mongo_client[app.config["MONGODB_DATABASE"]]
    return mongo_db


def init_db():
    database = get_db()
    database.users.create_index("email", unique=True)
    database.news_detection_history.create_index([("user_id", ASCENDING), ("detected_at", DESCENDING)])
    database.feedback.create_index("created_at")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def api_login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentication required."}), 401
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
    try:
        return get_db().users.find_one({"_id": ObjectId(session["user_id"])})
    except Exception:
        session.clear()
        return None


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
    if not app.config["MONGODB_URI"]:
        if request.endpoint not in {"index", "about", "contact", "login", "register"}:
            flash("Database connection is not configured.", "danger")
            return redirect(url_for("index"))
        return
    try:
        init_db()
    except Exception as error:
        app.logger.error("MongoDB connection failed: %s", error)
        if request.endpoint not in {"index", "about", "contact"}:
            flash("Database temporarily unavailable. Please try again later.", "danger")
            return redirect(url_for("index"))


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
            database = get_db()
            try:
                database.users.insert_one({
                    "full_name": name,
                    "email": email,
                    "password_hash": generate_password_hash(password),
                    "is_admin": False,
                })
                flash("Registration successful. Please log in.", "success")
                return redirect(url_for("login"))
            except Exception as error:
                if "duplicate" not in str(error).lower():
                    raise
                flash("An account with this email already exists.", "danger")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        database = get_db()
        user = database.users.find_one({"email": email})
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = str(user["_id"])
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
    database = get_db()
    history = list(database.news_detection_history.find(
        {"user_id": session["user_id"]},
    ).sort("detected_at", DESCENDING).limit(5))
    counts = list(database.news_detection_history.aggregate([
        {"$match": {"user_id": session["user_id"]}},
        {"$group": {"_id": "$prediction", "count": {"$sum": 1}}},
    ]))
    counts = [{"prediction": row["_id"], "count": row["count"]} for row in counts]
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
        database = get_db()
        result = database.news_detection_history.insert_one({
            "user_id": session["user_id"],
            "news_text": news_text,
            "source_url": source_url or None,
            "prediction": prediction,
            "confidence": confidence,
            "explanation": explanation,
            "detected_at": __import__("datetime").datetime.utcnow(),
        })
        detection_id = str(result.inserted_id)
        session["last_detection_id"] = detection_id
        return redirect(url_for("result", detection_id=detection_id))
    return render_template("detect.html")


@app.route("/result/<detection_id>")
@login_required
def result(detection_id):
    database = get_db()
    detection = database.news_detection_history.find_one({
        "_id": ObjectId(detection_id), "user_id": session["user_id"]
    })
    if not detection:
        flash("Prediction not found.", "danger")
        return redirect(url_for("history"))
    return render_template("result.html", detection=detection)


@app.route("/history")
@login_required
def history():
    query = request.args.get("q", "").strip()
    database = get_db()
    if query:
        rows = list(database.news_detection_history.find({
            "user_id": session["user_id"],
            "$or": [
                {"news_text": {"$regex": query, "$options": "i"}},
                {"prediction": {"$regex": query, "$options": "i"}},
            ],
        }).sort("detected_at", DESCENDING))
    else:
        rows = list(database.news_detection_history.find(
            {"user_id": session["user_id"]},
        ).sort("detected_at", DESCENDING))
    return render_template("history.html", history=rows, query=query)


@app.route("/history/clear", methods=["POST"])
@login_required
def clear_history():
    get_db().news_detection_history.delete_many({"user_id": session["user_id"]})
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
    get_db().feedback.insert_one({
        "user_id": session["user_id"], "rating": rating, "comments": comments,
    })
    flash("Thank you for your feedback.", "success")
    return redirect(url_for("dashboard"))


@app.route("/api/predict", methods=["POST"])
@api_login_required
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


@app.route("/api/auth/register", methods=["POST"])
def api_register():
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("full_name", "")).strip()
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    if len(name) < 2 or len(password) < 8 or "@" not in email:
        return jsonify({"error": "Enter a valid name, email and a password of at least 8 characters."}), 400
    try:
        get_db().users.insert_one({
            "full_name": name,
            "email": email,
            "password_hash": generate_password_hash(password),
            "is_admin": False,
        })
    except Exception as error:
        if "duplicate" not in str(error).lower():
            app.logger.exception("Registration failed")
            return jsonify({"error": "Registration failed."}), 500
        return jsonify({"error": "An account with this email already exists."}), 409
    return jsonify({"message": "Registration successful."}), 201


@app.route("/api/auth/login", methods=["POST"])
def api_login():
    payload = request.get_json(silent=True) or {}
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    user = get_db().users.find_one({"email": email})
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password."}), 401
    session.clear()
    session["user_id"] = str(user["_id"])
    session["is_admin"] = bool(user["is_admin"])
    session.permanent = True
    return jsonify({
        "user": {
            "id": str(user["_id"]),
            "full_name": user["full_name"],
            "email": user["email"],
            "is_admin": bool(user["is_admin"]),
        }
    })


@app.route("/api/auth/me")
@api_login_required
def api_me():
    user = get_db().users.find_one({"_id": ObjectId(session["user_id"])})
    if not user:
        session.clear()
        return jsonify({"error": "Authentication required."}), 401
    return jsonify({
        "user": {
            "id": str(user["_id"]),
            "full_name": user["full_name"],
            "email": user["email"],
            "is_admin": bool(user["is_admin"]),
        }
    })


@app.route("/api/auth/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"message": "Logged out."})


@app.route("/api/detect", methods=["POST"])
@api_login_required
def api_detect():
    payload = request.get_json(silent=True) or {}
    news_text = str(payload.get("news_text", "")).strip()
    source_url = str(payload.get("source_url", "")).strip()
    if source_url:
        try:
            news_text = fetch_url_text(source_url)
        except (requests.RequestException, ValueError) as error:
            return jsonify({"error": str(error)}), 400
    if len(news_text) < 80:
        return jsonify({"error": "Please enter at least 80 characters of article text."}), 400
    try:
        prediction, confidence, explanation = predictor.predict(news_text, app.config["UNCERTAIN_THRESHOLD"])
    except RuntimeError as error:
        return jsonify({"error": str(error)}), 503
    result = get_db().news_detection_history.insert_one({
        "user_id": session["user_id"],
        "news_text": news_text,
        "source_url": source_url or None,
        "prediction": prediction,
        "confidence": confidence,
        "explanation": explanation,
        "detected_at": __import__("datetime").datetime.utcnow(),
    })
    return jsonify({
        "id": str(result.inserted_id),
        "prediction": prediction,
        "confidence": round(confidence * 100, 2),
        "explanation": explanation,
        "news_text": news_text,
    }), 201


@app.route("/api/history")
@api_login_required
def api_history():
    query = request.args.get("q", "").strip()
    collection = get_db().news_detection_history
    filters = {"user_id": session["user_id"]}
    if query:
        filters["$or"] = [
            {"news_text": {"$regex": query, "$options": "i"}},
            {"prediction": {"$regex": query, "$options": "i"}},
        ]
    rows = list(collection.find(filters).sort("detected_at", DESCENDING))
    for row in rows:
        row["id"] = str(row.pop("_id"))
        row["detected_at"] = row["detected_at"].isoformat()
    return jsonify({"history": rows})


@app.route("/api/health")
def api_health():
    try:
        get_db().command("ping")
        model_loaded = predictor.model is not None
        return jsonify({
            "status": "ok",
            "database": "connected",
            "model_loaded": model_loaded,
        })
    except Exception as error:
        app.logger.exception("Health check failed")
        return jsonify({
            "status": "degraded",
            "database": "disconnected",
            "model_loaded": predictor.model is not None,
        }), 503


@app.route("/admin")
@login_required
@admin_required
def admin():
    database = get_db()
    users = list(database.users.find({}, {"password_hash": 0}).sort("_id", DESCENDING))
    detections = list(database.news_detection_history.aggregate([
        {"$group": {"_id": "$prediction", "count": {"$sum": 1}}},
    ]))
    detections = [{"prediction": row["_id"], "count": row["count"]} for row in detections]
    feedback_rows = list(database.feedback.find().sort("_id", DESCENDING))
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


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    if isinstance(error, HTTPException):
        return error
    app.logger.exception("Unhandled application error")
    if request.path.startswith("/api/"):
        return jsonify({"error": "An unexpected server error occurred."}), 500
    return render_template("error.html"), 500


if __name__ == "__main__":
    init_db()
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")

