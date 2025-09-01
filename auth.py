import sqlite3
import bcrypt
from db import get_secure_db_path

def ensure_default_admin():
    conn = sqlite3.connect(get_secure_db_path())
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
    admin_count = cursor.fetchone()[0]

    if admin_count == 0:
        hashed_password = bcrypt.hashpw("admin123".encode("utf-8"), bcrypt.gensalt())
        try:
            cursor.execute(
                "INSERT INTO users (initials, password, role) VALUES (?, ?, ?)",
                ("admin", hashed_password, "admin")
            )
            conn.commit()
            print("✅ Default admin created: admin / admin123")
        except sqlite3.IntegrityError:
            pass
    conn.close()

def get_user(initials):
    initials = initials.strip().lower()
    conn = sqlite3.connect(get_secure_db_path())
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE LOWER(initials) = ?", (initials,))
    user = cursor.fetchone()
    conn.close()
    return user

def check_password(plain_password, hashed_password):
    try:
        if isinstance(hashed_password, str):
            hashed_password = hashed_password.encode("utf-8")
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password)
    except Exception:
        return False

def create_user(initials, password, role='user'):
    initials = initials.strip().lower()
    hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    conn = sqlite3.connect(get_secure_db_path())
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (initials, password, role) VALUES (?, ?, ?)",
                       (initials, hashed_password, role))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def delete_user(initials):
    initials = initials.strip().lower()
    conn = sqlite3.connect(get_secure_db_path())
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE LOWER(initials) = ?", (initials,))
    conn.commit()
    conn.close()

def get_all_users():
    conn = sqlite3.connect(get_secure_db_path())
    cursor = conn.cursor()
    cursor.execute("SELECT initials, role FROM users")
    users = cursor.fetchall()
    conn.close()
    return users

def update_password(initials, new_password):
    initials = initials.strip().lower()
    hashed_password = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt())
    conn = sqlite3.connect(get_secure_db_path())
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET password = ? WHERE LOWER(initials) = ?",
                   (hashed_password, initials))
    conn.commit()
    conn.close()
