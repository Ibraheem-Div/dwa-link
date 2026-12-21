import sqlite3

DB_NAME="dwalink.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn
def init_db():
    conn = get_db()
    #جدول طلبات المريض 
    conn.execute("""
    CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT NOT NULL,
            area TEXT NOT NULL,
            medicine TEXT NOT NULL,
            notes TEXT,
            image_filename TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP) 
    """)

    # جدول ردود الصيدليات
    conn.execute("""
        CREATE TABLE IF NOT EXISTS replies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_id INTEGER NOT NULL,
            pharmacy_name TEXT NOT NULL,
            status TEXT NOT NULL,
            price TEXT,
            address TEXT,
            FOREIGN KEY (request_id) REFERENCES requests(id)
        )
    """)
    # جدول المستخدمين
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            display_name TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def add_request(patient_name, area, medicine, notes, image_filename):
    conn = get_db()
    conn.execute(
        """INSERT INTO requests (patient_name, area, medicine, notes, image_filename)
           VALUES (?, ?, ?, ?, ?)""",
        (patient_name, area, medicine, notes, image_filename),
    )
    conn.commit()
    conn.close()


def add_reply(request_id, pharmacy_name, status, price, address):
    conn = get_db()
    conn.execute(
        """INSERT INTO replies (request_id, pharmacy_name, status, price, address)
           VALUES (?, ?, ?, ?, ?)""",
        (request_id, pharmacy_name, status, price, address),
    )
    conn.commit()
    conn.close()

def get_all_requests_with_replies():
    conn = get_db()
    reqs = conn.execute("SELECT * FROM requests ORDER BY id DESC").fetchall()
    data = []
    for r in reqs:
        reps = conn.execute(
            "SELECT * FROM replies WHERE request_id = ?", (r["id"],)
        ).fetchall()
        data.append({"req": r, "replies": reps})
    conn.close()
    return data

def create_user(username, password_hash, role, display_name):
    conn = get_db()
    try:
        conn.execute(
            """INSERT INTO users (username, password_hash, role, display_name)
               VALUES (?, ?, ?, ?)""",
            (username, password_hash, role, display_name),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_user(username):
    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()
    return user

def get_dashboard_stats():
    conn = get_db()
    patients_count = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'patient'").fetchone()[0]
    pharmacies_count = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'pharmacy'").fetchone()[0]
    requests_count = conn.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
    replies_count = conn.execute("SELECT COUNT(*) FROM replies").fetchone()[0]
    recent_requests = conn.execute(
        "SELECT COUNT(*) FROM requests WHERE created_at >= datetime('now', '-2 hours')"
    ).fetchone()[0]
    users_list = conn.execute(
        "SELECT id, username, role, display_name FROM users ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return {
        "patients": patients_count,
        "pharmacies": pharmacies_count,
        "requests": requests_count,
        "replies": replies_count,
        "recent_requests": recent_requests,
        "users": users_list,
    }

def delete_user(user_id):
    conn = get_db()
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()