from flask import Flask, render_template, request, redirect, url_for, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__, instance_relative_config=True)
app.secret_key = "change-this-key"

# Ensure instance folder exists
os.makedirs(app.instance_path, exist_ok=True)

# SQLite database config
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///blood.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# MODELS
class Donor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    blood_group = db.Column(db.String(10), nullable=False)
    city = db.Column(db.String(120), nullable=False)
    availability = db.Column(db.Boolean, default=True)


class BloodRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    contact = db.Column(db.String(120), nullable=False)
    blood_group = db.Column(db.String(10), nullable=False)
    city = db.Column(db.String(120), nullable=False)
    urgency = db.Column(db.String(20), nullable=False)
    message = db.Column(db.Text)


# CLI helper to create tables: `python app.py` once
with app.app_context():
    db.create_all()


# HELPERS
def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    return db.session.get(Donor, uid)


# ROUTES
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        blood_group = request.form["blood_group"]
        city = request.form["city"]
        availability = request.form.get("availability") == "on"

        existing = Donor.query.filter_by(email=email).first()
        if existing:
            return render_template("register.html", error="Email already registered")

        donor = Donor(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            blood_group=blood_group,
            city=city,
            availability=availability,
        )
        db.session.add(donor)
        db.session.commit()
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = Donor.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            session["user_id"] = user.id
            return redirect(url_for("dashboard"))
        return render_template("login.html", error="Invalid credentials")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/dashboard")
def dashboard():
    user = current_user()
    if not user:
        return redirect(url_for("login"))

    matches = BloodRequest.query.filter_by(
        blood_group=user.blood_group,
        city=user.city
    ).all()

    return render_template("dashboard.html", user=user, matches=matches)


@app.route("/requests", methods=["GET", "POST"])
def requests_page():
    if request.method == "POST":
        name = request.form["name"]
        contact = request.form["contact"]
        blood_group = request.form["blood_group"]
        city = request.form["city"]
        urgency = request.form["urgency"]
        message = request.form.get("message", "")

        req_obj = BloodRequest(
            name=name,
            contact=contact,
            blood_group=blood_group,
            city=city,
            urgency=urgency,
            message=message
        )
        db.session.add(req_obj)
        db.session.commit()
        return redirect(url_for("requests_page"))

    all_requests = BloodRequest.query.order_by(BloodRequest.id.desc()).all()
    return render_template("requests.html", blood_requests=all_requests)


# JSON APIs for frontend JS (optional)
@app.route("/api/requests")
def api_get_requests():
    data = [
        {
            "id": r.id,
            "name": r.name,
            "contact": r.contact,
            "blood_group": r.blood_group,
            "city": r.city,
            "urgency": r.urgency,
            "message": r.message,
        }
        for r in BloodRequest.query.all()
    ]
    return jsonify(data)





@app.route("/api/match", methods=["POST"])
def api_match():
    data = request.get_json() or {}
    blood_group = data.get("blood_group")
    city = data.get("city")

    q = BloodRequest.query
    if blood_group:
        q = q.filter_by(blood_group=blood_group)
    if city:
        q = q.filter(BloodRequest.city.ilike(city))

    matches = q.all()
    result = [
        {
            "id": r.id,
            "name": r.name,
            "contact": r.contact,
            "blood_group": r.blood_group,
            "city": r.city,
            "urgency": r.urgency,
            "message": r.message,
        }
        for r in matches
    ]
    return jsonify(result)


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
