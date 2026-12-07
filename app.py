import os
import uuid
from functools import wraps
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from database import init_db, get_db, close_db
from ai_engine import classify_report

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-development-secret-key")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
init_db()
app.teardown_appcontext(close_db)

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            abort(403)
        return fn(*args, **kwargs)
    return wrapper

@app.context_processor
def inject_globals():
    return {"current_year": datetime.now().year}

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter all details. Password must contain at least 8 characters.", "danger")
            return render_template("register.html")
        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'student')",
                (name, email, generate_password_hash(password))
            )
            db.commit()
            flash("Account created. You can now log in.", "success")
            return redirect(url_for("login"))
        except Exception:
            flash("That email is already registered. Please log in.", "warning")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            return redirect(url_for("admin_dashboard" if user["role"] == "admin" else "dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    reports = db.execute(
        "SELECT * FROM reports WHERE user_id = ? ORDER BY created_at DESC LIMIT 6",
        (session["user_id"],)
    ).fetchall()
    stats = db.execute("""
        SELECT COUNT(*) AS total,
        SUM(CASE WHEN status='Resolved' THEN 1 ELSE 0 END) AS resolved,
        SUM(CASE WHEN status!='Resolved' THEN 1 ELSE 0 END) AS active
        FROM reports WHERE user_id=?
    """, (session["user_id"],)).fetchone()
    return render_template("dashboard.html", reports=reports, stats=stats)

@app.route("/report", methods=["GET", "POST"])
@login_required
def report():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        location = request.form.get("location", "").strip()
        if not title or not description or not location:
            flash("Please complete all required fields.", "danger")
            return render_template("report.html")
        category, priority, explanation = classify_report(title + " " + description)
        image_name = None
        file = request.files.get("photo")
        if file and file.filename:
            if not allowed_file(file.filename):
                flash("Upload a PNG, JPG, JPEG or WEBP image only.", "danger")
                return render_template("report.html")
            ext = secure_filename(file.filename).rsplit(".", 1)[1].lower()
            image_name = f"{uuid.uuid4().hex}.{ext}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], image_name))
        report_id = "SC-" + uuid.uuid4().hex[:8].upper()
        db = get_db()
        cursor = db.execute("""
            INSERT INTO reports
            (report_code, user_id, title, description, location, category, priority, ai_note, image, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted')
        """, (report_id, session["user_id"], title, description, location,
              category, priority, explanation, image_name))
        db.execute(
            "INSERT INTO status_history (report_id, status, note) VALUES (?, 'Submitted', 'Report submitted by student')",
            (cursor.lastrowid,)
        )
        db.commit()
        flash(f"Report submitted successfully. Reference: {report_id}", "success")
        return redirect(url_for("my_reports"))
    return render_template("report.html")

@app.route("/my-reports")
@login_required
def my_reports():
    reports = get_db().execute(
        "SELECT * FROM reports WHERE user_id=? ORDER BY created_at DESC",
        (session["user_id"],)
    ).fetchall()
    return render_template("my_reports.html", reports=reports)

@app.route("/report/<int:report_id>")
@login_required
def report_detail(report_id):
    db = get_db()
    report = db.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    if not report:
        abort(404)
    if session.get("role") != "admin" and report["user_id"] != session["user_id"]:
        abort(403)
    history = db.execute(
        "SELECT * FROM status_history WHERE report_id=? ORDER BY created_at DESC",
        (report_id,)
    ).fetchall()
    return render_template("report_detail.html", report=report, history=history)

@app.route("/admin")
@admin_required
def admin_dashboard():
    db = get_db()
    reports = db.execute("""
        SELECT reports.*, users.name AS reporter
        FROM reports JOIN users ON users.id=reports.user_id
        ORDER BY reports.created_at DESC
    """).fetchall()
    stats = db.execute("""
        SELECT COUNT(*) AS total,
        SUM(CASE WHEN status='Submitted' THEN 1 ELSE 0 END) AS submitted,
        SUM(CASE WHEN status='In Progress' THEN 1 ELSE 0 END) AS progress,
        SUM(CASE WHEN status='Resolved' THEN 1 ELSE 0 END) AS resolved
        FROM reports
    """).fetchone()
    category_rows = db.execute(
        "SELECT category, COUNT(*) AS count FROM reports GROUP BY category"
    ).fetchall()
    return render_template("admin.html", reports=reports, stats=stats, category_rows=category_rows)

@app.route("/admin/report/<int:report_id>/status", methods=["POST"])
@admin_required
def update_status(report_id):
    status = request.form.get("status")
    note = request.form.get("note", "").strip() or "Status updated by campus administrator"
    valid = {"Submitted", "Reviewed", "In Progress", "Resolved"}
    if status not in valid:
        abort(400)
    db = get_db()
    exists = db.execute("SELECT id FROM reports WHERE id=?", (report_id,)).fetchone()
    if not exists:
        abort(404)
    db.execute("UPDATE reports SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (status, report_id))
    db.execute("INSERT INTO status_history (report_id, status, note) VALUES (?, ?, ?)",
               (report_id, status, note))
    db.commit()
    flash("Report status updated.", "success")
    return redirect(url_for("admin_dashboard"))

@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="You do not have permission to view this page."), 403

@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, message="The page or report could not be found."), 404

@app.errorhandler(413)
def too_large(_):
    flash("Image is too large. Maximum upload size is 5 MB.", "danger")
    return redirect(request.referrer or url_for("report"))

if __name__ == "__main__":
    app.run(debug=True)
