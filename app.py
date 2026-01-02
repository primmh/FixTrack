from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime
import pytz

app = Flask(__name__)
app.secret_key = "fixtracksecret"
DB_PATH = "FixTrack.db"

# Fixed appliance types
APPLIANCE_TYPES = ['Air-Condition', 'Chair', 'Outlet', 'Window', 'Board', 'Wall', 'TV']

# ----- Login -----
@app.route("/", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, role FROM users WHERE username=? AND password=?", (username, password))
        user = cursor.fetchone()
        conn.close()
        if user:
            session["user_id"] = user[0]
            session["username"] = user[1]
            session["role"] = user[2]
            return redirect("/dashboard")
        else:
            error = "Invalid username or password"
    return render_template("auth.html", title="Login", heading="Login", button_text="Login", error=error, is_login=True)

# ----- Sign-Up -----
@app.route("/signup", methods=["GET", "POST"])
def signup():
    error = ""
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", (username, password, "user"))
            conn.commit()
            conn.close()
            return redirect("/")
        except sqlite3.IntegrityError:
            error = "Username already exists"
    return render_template("auth.html", title="Sign Up", heading="Create Account", button_text="Sign Up", error=error, is_login=False)

# ----- Dashboard -----
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    appliances = []
    status_counts = {}

    if session.get("role") == "admin":
        for appliance in APPLIANCE_TYPES:
            cursor.execute("SELECT COUNT(*) FROM reports r JOIN appliances a ON r.appliance_id = a.id WHERE a.name=?", (appliance,))
            count = cursor.fetchone()[0]
            appliances.append((appliance, count))
        cursor.execute("SELECT status, COUNT(*) FROM reports GROUP BY status")
        status_counts = dict(cursor.fetchall())
    else:
        for appliance in APPLIANCE_TYPES:
            cursor.execute("SELECT COUNT(*) FROM reports r JOIN appliances a ON r.appliance_id = a.id WHERE a.name=? AND r.user_id=?", (appliance, session["user_id"]))
            count = cursor.fetchone()[0]
            appliances.append((appliance, count))
        cursor.execute("SELECT status, COUNT(*) FROM reports WHERE user_id=? GROUP BY status", (session["user_id"],))
        status_counts = dict(cursor.fetchall())

    conn.close()
    return render_template("dashboard.html", appliances=appliances, status_counts=status_counts)

# ----- Add Appliance -----
@app.route("/add_appliance", methods=["GET", "POST"])
def add_appliance():
    if "user_id" not in session or session.get("role") != "admin":
        return "Access denied", 403
    if request.method == "POST":
        name = request.form["name"]
        if name not in APPLIANCE_TYPES:
            return "Invalid appliance type", 400
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO appliances (name) VALUES (?)", (name,))
        conn.commit()
        conn.close()
        return redirect("/dashboard")
    return render_template("add_appliance.html")

# ----- Add Report -----
@app.route("/add_report", methods=["GET", "POST"])
def add_report():
    if "user_id" not in session:
        return redirect("/")

    # Fetch appliances from DB and filter by fixed types
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM appliances")
    all_appliances = cursor.fetchall()
    conn.close()

    # Build dropdown list: one per fixed type, keep DB id if exists
    appliances_for_dropdown = []
    added_types = set()
    for a in all_appliances:
        name = "Chair" if a[1].lower() == "chairs" else a[1]
        if name in APPLIANCE_TYPES and name not in added_types:
            appliances_for_dropdown.append({'id': a[0], 'name': name})
            added_types.add(name)

    if request.method == "POST":
        appliance_id = request.form.get("appliance_id")
        strand = request.form.get("strand")
        section = request.form.get("section")
        building = request.form.get("building")
        room_number = request.form.get("room_number")
        seat_number = request.form.get("seat_number")
        issue = request.form.get("issue")

        if not appliance_id:
            return "Invalid appliance selected", 400

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO reports
            (appliance_id, strand, section, building, room_number, seat_number, issue, user_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (appliance_id, strand, section, building, room_number, seat_number if seat_number else None, issue, session["user_id"]))
        conn.commit()
        conn.close()
        return redirect("/dashboard")

    return render_template("add_report.html", appliances=appliances_for_dropdown)

# ----- Report History -----
@app.route("/reports")
def reports():
    if "user_id" not in session:
        return redirect("/")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    ph_tz = pytz.timezone("Asia/Manila")

    if session.get("role") == "admin":
        cursor.execute("""
            SELECT r.id, a.name, r.strand, r.section, r.building, r.room_number, r.seat_number,
                   r.issue, r.status, r.created_at, u.username
            FROM reports r
            JOIN appliances a ON r.appliance_id = a.id
            LEFT JOIN users u ON r.user_id = u.id
            ORDER BY r.created_at DESC
        """)
        report_list = cursor.fetchall()
        report_list_local = []
        for r in report_list:
            try:
                created_at_utc = datetime.strptime(r[9], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                created_at_utc = datetime.utcnow()
            created_at_local = created_at_utc.replace(tzinfo=pytz.utc).astimezone(ph_tz)
            report_list_local.append(r[:9] + (created_at_local.strftime("%Y-%m-%d %H:%M:%S"), r[10]))
    else:
        cursor.execute("""
            SELECT r.id, a.name, r.strand, r.section, r.building, r.room_number, r.seat_number,
                   r.issue, r.status, r.created_at
            FROM reports r
            JOIN appliances a ON r.appliance_id = a.id
            WHERE r.user_id = ?
            ORDER BY r.created_at DESC
        """, (session["user_id"],))
        report_list = cursor.fetchall()
        report_list_local = []
        for r in report_list:
            try:
                created_at_utc = datetime.strptime(r[9], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                created_at_utc = datetime.utcnow()
            created_at_local = created_at_utc.replace(tzinfo=pytz.utc).astimezone(ph_tz)
            report_list_local.append(r[:9] + (created_at_local.strftime("%Y-%m-%d %H:%M:%S"),))

    conn.close()
    return render_template("reports.html", reports=report_list_local)

# ----- Users (Admin only) -----
@app.route("/users")
def users():
    if "user_id" not in session or session.get("role") != "admin":
        return "Access denied", 403
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, role FROM users WHERE role='user'")
    all_users = cursor.fetchall()
    conn.close()
    return render_template("users.html", users=all_users)

# ----- Update Report Status (Admin only) -----
@app.route("/update_report/<int:report_id>", methods=["POST"])
def update_report(report_id):
    if "user_id" not in session or session.get("role") != "admin":
        return "Access denied", 403
    new_status = request.form.get("status")
    if new_status not in ["Pending", "In Progress", "Completed"]:
        return "Invalid status", 400
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE reports SET status=? WHERE id=?", (new_status, report_id))
    conn.commit()
    conn.close()
    return redirect("/reports")

# ----- Logout -----
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ----- Run Flask App -----
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)