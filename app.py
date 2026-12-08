
from flask import Flask, render_template, request, redirect, url_for, session
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash
import sqlite3
from functools import wraps

app = Flask(__name__)

import os

app.secret_key = os.environ.get("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY environment variable is missing!")
app.config["SESSION_COOKIE_SECURE"] = False
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
csrf = CSRFProtect(app)

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD_HASH = "pbkdf2:sha256:1000000$0U4XCogmBAC3hLzk$d73caf692b20fa55b6e9e0b854481f70291863c8a79bb1191e8cfcacf6f74c7e"

DATABASE = "school.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS enquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student TEXT,
            parent TEXT,
            mobile TEXT,
            class_name TEXT,
            address TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS notices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            description TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            mobile TEXT,
            message TEXT
        )
    """)

    conn.commit()
    conn.close()


init_db()


def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return function(*args, **kwargs)
    return wrapper



@app.route("/")
def home():

    conn = get_db()

    notices = conn.execute(
        "SELECT * FROM notices ORDER BY id DESC LIMIT 5"
    ).fetchall()

    conn.close()

    return render_template(
        "index.html",
        notices=notices
    )



@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/admissions", methods=["GET", "POST"])
def admissions():

    if request.method == "POST":

        student = request.form["student"]
        parent = request.form["parent"]
        mobile = request.form["mobile"]
        class_name = request.form["class_name"]
        address = request.form["address"]

        conn = get_db()

        conn.execute("""
            INSERT INTO enquiries
            (student, parent, mobile, class_name, address)
            VALUES (?, ?, ?, ?, ?)
        """, (student, parent, mobile, class_name, address))

        conn.commit()
        conn.close()

        return render_template(
            "admissions.html",
            message="Admission enquiry submitted successfully!"
        )

    return render_template("admissions.html")
@app.route("/admin/delete-enquiry/<int:enquiry_id>", methods=["POST"])
def delete_enquiry(enquiry_id):

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()

    conn.execute(
        "DELETE FROM enquiries WHERE id = ?",
        (enquiry_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("admin_dashboard"))
@app.route("/admin/delete-contact-message/<int:message_id>", methods=["POST"])
@admin_required
def delete_contact_message(message_id):

    conn = get_db()

    conn.execute(
        "DELETE FROM contact_messages WHERE id = ?",
        (message_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("admin_dashboard"))    
@app.route("/contact", methods=["GET", "POST"])
def contact():

    message = None

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        mobile = request.form.get("mobile", "").strip()
        user_message = request.form.get("message", "").strip()

        if not all([name, email, mobile, user_message]):
            message = "Please fill all fields."

        elif not mobile.isdigit() or len(mobile) != 10:
            message = "Please enter a valid 10 digit mobile number."

        else:
            conn = get_db()

            conn.execute("""
                INSERT INTO contact_messages
                (name, email, mobile, message)
                VALUES (?, ?, ?, ?)
            """, (name, email, mobile, user_message))

            conn.commit()
            conn.close()

            message = "Thank you! Your message has been submitted successfully."

    return render_template("contact.html", message=message)


@app.route("/gallery")
def gallery():
    return render_template("gallery.html")

@app.route("/notices")
def notices():

    conn = get_db()

    all_notices = conn.execute(
        "SELECT * FROM notices ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "notices.html",
        notices=all_notices
    )


@app.route("/admin/add-notice", methods=["POST"])
@admin_required
def add_notice():

    title = request.form["title"].strip()
    description = request.form["description"].strip()

    if title and description:

        conn = get_db()

        conn.execute(
            "INSERT INTO notices (title, description) VALUES (?, ?)",
            (title, description)
        )

        conn.commit()
        conn.close()

    return redirect(url_for("admin_dashboard"))


@app.route("/admin/delete-notice/<int:notice_id>", methods=["POST"])
@admin_required
def delete_notice(notice_id):

    conn = get_db()

    conn.execute(
        "DELETE FROM notices WHERE id = ?",
        (notice_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("admin_dashboard"))

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
            session["admin"] = True
            return redirect(url_for("admin_dashboard"))

        return render_template(
            "admin_login.html",
            error="Invalid username or password!"
        )

    return render_template("admin_login.html")


@app.route("/admin")
@admin_required
def admin_dashboard():
    conn = get_db()

    enquiries = conn.execute(
        "SELECT * FROM enquiries ORDER BY id DESC"
    ).fetchall()

    notices = conn.execute(
        "SELECT * FROM notices ORDER BY id DESC"
    ).fetchall()

    contact_messages = conn.execute(
        "SELECT * FROM contact_messages ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "admin.html",
        enquiries=enquiries,
        notices=notices,
        contact_messages=contact_messages
    )


@app.route("/admin-logout", methods=["POST"])
def admin_logout():

    session.clear()

    return redirect(url_for("admin_login"))


if __name__ == "__main__":
    app.run(debug=False)
