import sqlite3
from datetime import datetime, date
from db import get_secure_db_path  # Ensures it uses the correct path

DB_PATH = get_secure_db_path()

# Log attendance (login/logout)
def log_attendance(initials, action):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    initials = initials.lower()
    today = date.today().isoformat()

    c.execute("SELECT id, login_time, logout_time FROM attendance WHERE user_initials = ? AND date = ?", (initials, today))
    record = c.fetchone()

    now = datetime.now().strftime('%H:%M:%S')

    if action == 'login':
        if record:
            if record[1]:
                conn.close()
                return False, "Login already recorded for today."
            else:
                c.execute("UPDATE attendance SET login_time = ? WHERE id = ?", (now, record[0]))
        else:
            c.execute("INSERT INTO attendance (user_initials, date, login_time) VALUES (?, ?, ?)", (initials, today, now))
        conn.commit()
        conn.close()
        return True, "Login recorded."

    elif action == 'logout':
        if not record:
            conn.close()
            return False, "You haven't logged in today."
        if not record[1]:
            conn.close()
            return False, "You must log in before logging out."
        if record[2]:
            conn.close()
            return False, "Logout already recorded for today."

        c.execute("UPDATE attendance SET logout_time = ? WHERE id = ?", (now, record[0]))
        conn.commit()
        conn.close()
        return True, "Logout recorded."

    conn.close()
    return False, "Invalid action."


def get_attendance_records():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""SELECT user_initials, date, login_time, logout_time FROM attendance ORDER BY date DESC""")
    records = c.fetchall()
    conn.close()
    return records


def get_filtered_records(query):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT user_initials, date, login_time, logout_time
        FROM attendance
        WHERE LOWER(user_initials) LIKE LOWER(?) OR date LIKE ?
        ORDER BY date DESC
    """, (f"%{query}%", f"%{query}%"))
    filtered_records = c.fetchall()
    conn.close()
    return filtered_records


def delete_user_attendance(initials):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM attendance WHERE user_initials = ?", (initials,))
    conn.commit()
    conn.close()


def delete_attendance_by_filter(query):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        DELETE FROM attendance
        WHERE LOWER(user_initials) LIKE LOWER(?) OR date LIKE ?
    """, (f"%{query}%", f"%{query}%"))
    conn.commit()
    conn.close()


def delete_all_attendance():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM attendance")
    conn.commit()
    conn.close()
