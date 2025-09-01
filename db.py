import sqlite3
import os
import sys

def get_secure_db_path():
    """Returns path to the secure database location (e.g., AppData or hidden folder)"""
    if getattr(sys, 'frozen', False):
        base_dir = os.path.join(os.environ.get('APPDATA', '.'), 'TIRD_Attendance')
    else:
        base_dir = os.path.join(os.getcwd(), '.secure_data')

    if not os.path.exists(base_dir):
        os.makedirs(base_dir)
    
    return os.path.join(base_dir, "attendance.db")

def init_db():
    db_path = get_secure_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            initials TEXT UNIQUE NOT NULL,
            password BLOB NOT NULL,
            role TEXT CHECK(role IN ('user', 'admin')) NOT NULL
        )
    """)

    # Create attendance table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_initials TEXT NOT NULL,
            date TEXT NOT NULL,
            login_time TEXT,
            logout_time TEXT
        )
    """)

    conn.commit()
    conn.close()
