import sqlite3

DB_PATH = "FixTrack.db"

def login():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    print("=== FixTrack Login ===")
    username = input("Username: ")
    password = input("Password: ")

    cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = cursor.fetchone()

    conn.close()
    if user:
        print(f"Login successful! Welcome {user[1]} ({user[3]})\n")
        return True
    else:
        print("Login failed. Invalid username or password.\n")
        return False

def show_dashboard():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    print("=== Dashboard ===")
    cursor.execute("""
        SELECT a.id, a.name, a.location, COUNT(r.id) AS report_count
        FROM appliances a
        LEFT JOIN reports r ON a.id = r.appliance_id
        GROUP BY a.id
    """)
    appliances = cursor.fetchall()
    for a in appliances:
        print(f"{a[0]}. {a[1]} (Location: {a[2]}) - {a[3]} report(s)")
    print()
    conn.close()

def add_appliance():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    print("=== Add Appliance ===")
    name = input("Appliance Name: ")
    location = input("Location: ")
    cursor.execute("INSERT INTO appliances (name, location) VALUES (?, ?)", (name, location))
    conn.commit()
    print(f"Appliance '{name}' added successfully!\n")
    conn.close()

def add_report():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    print("=== Add Report ===")
    show_dashboard()
    appliance_id = int(input("Enter Appliance ID for the report: "))
    issue = input("Issue description: ")
    cursor.execute("INSERT INTO reports (appliance_id, issue) VALUES (?, ?)", (appliance_id, issue))
    conn.commit()
    print("Report added successfully!\n")
    conn.close()

def show_reports():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    print("=== Report History ===")
    cursor.execute("""
        SELECT r.id, a.name, a.location, r.issue, r.status, r.created_at
        FROM reports r
        JOIN appliances a ON r.appliance_id = a.id
    """)
    reports = cursor.fetchall()
    for r in reports:
        print(f"{r[0]}. {r[1]} ({r[2]}) - {r[3]} | Status: {r[4]} | Created: {r[5]}")
    print()
    conn.close()

def main_menu():
    while True:
        print("=== FixTrack Menu ===")
        print("1. Dashboard")
        print("2. Add Appliance")
        print("3. Add Report")
        print("4. Show Report History")
        print("5. Exit")
        choice = input("Enter choice: ")

        if choice == "1":
            show_dashboard()
        elif choice == "2":
            add_appliance()
        elif choice == "3":
            add_report()
        elif choice == "4":
            show_reports()
        elif choice == "5":
            print("Exiting FixTrack. Goodbye!")
            break
        else:
            print("Invalid choice, try again.\n")

if __name__ == "__main__":
    if login():
        main_menu()