
from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import init_db, get_db
from security import verify_transaction
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

# Initialize Flask application
app = Flask(__name__)
app.secret_key = "replace-with-a-random-secret-before-deployment"

# Initialize database
init_db()

# Admin credentials
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD_HASH = generate_password_hash("Fintech@123")


# Login protection
def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


# Home page
@app.route("/")
def home():
    if session.get("logged_in"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


# Login page
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if username == ADMIN_USERNAME and check_password_hash(
            ADMIN_PASSWORD_HASH, password
        ):
            session["logged_in"] = True
            return redirect(url_for("dashboard"))

        flash("Invalid username or password", "error")

    return render_template("login.html")


# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# Advanced dashboard with analytics
@app.route("/dashboard")
@login_required
def dashboard():

    db = get_db()

    total = db.execute(
        "SELECT COUNT(*) FROM transactions"
    ).fetchone()[0]

    approved = db.execute(
        "SELECT COUNT(*) FROM transactions WHERE status='APPROVED'"
    ).fetchone()[0]

    rejected = db.execute(
        "SELECT COUNT(*) FROM transactions WHERE status='REJECTED'"
    ).fetchone()[0]

    recent = db.execute(
        "SELECT * FROM transactions ORDER BY id DESC LIMIT 8"
    ).fetchall()

    daily = db.execute("""
        SELECT
            date(created_at) AS day,
            SUM(CASE WHEN status='APPROVED' THEN 1 ELSE 0 END) AS approved,
            SUM(CASE WHEN status='REJECTED' THEN 1 ELSE 0 END) AS rejected
        FROM transactions
        WHERE created_at >= datetime('now', '-6 days')
        GROUP BY date(created_at)
        ORDER BY day
    """).fetchall()

    chart_labels = [row["day"] for row in daily]
    chart_approved = [row["approved"] for row in daily]
    chart_rejected = [row["rejected"] for row in daily]

    db.close()

    return render_template(
        "dashboard.html",
        total=total,
        approved=approved,
        rejected=rejected,
        recent=recent,
        chart_labels=chart_labels,
        chart_approved=chart_approved,
        chart_rejected=chart_rejected
    )


# Transaction management
@app.route("/transactions", methods=["GET", "POST"])
@login_required
def transactions():

    db = get_db()

    if request.method == "POST":

        result = verify_transaction(
            db,
            request.form.get("transaction_id", ""),
            request.form.get("account", ""),
            request.form.get("amount", "")
        )

        flash(result["message"], result["status"].lower())

        db.close()

        return redirect(url_for("transactions"))

    records = db.execute(
        "SELECT * FROM transactions ORDER BY id DESC"
    ).fetchall()

    db.close()

    return render_template(
        "transactions.html",
        records=records
    )


# Security logs
@app.route("/security-logs")
@login_required
def security_logs():

    db = get_db()

    logs = db.execute(
        "SELECT * FROM security_logs ORDER BY id DESC"
    ).fetchall()

    db.close()

    return render_template(
        "security_logs.html",
        logs=logs
    )


# Start application
if __name__ == "__main__":
    app.run(debug=True)
