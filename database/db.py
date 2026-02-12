import sqlite3
import os
import sys


def resource_path(relative_path):
    """
    Get absolute path to resource
    Works for both development & PyInstaller EXE
    """
    if getattr(sys, 'frozen', False):
        base_path = os.path.dirname(sys.executable)
    else:
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    return os.path.join(base_path, relative_path)


def connect():
    db_path = resource_path(os.path.join("database", "church.db"))
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return sqlite3.connect(db_path)


def init_db():
    conn = connect()
    cur = conn.cursor()

    # ================= FAMILY TABLE =================
    # Represents ONLY the family name
    cur.execute("""
        CREATE TABLE IF NOT EXISTS families (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            family_name TEXT NOT NULL,
            date_of_join TEXT,
            transfer_status TEXT DEFAULT 'Active'
        )
    """)

    # ================= HOUSEHOLD / GUARDIAN TABLE =================
    # Each guardian = one household under a family
    cur.execute("""
        CREATE TABLE IF NOT EXISTS households (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            family_id INTEGER NOT NULL,
            guardian_name TEXT NOT NULL,
            contact_number TEXT,
            address TEXT,
            status TEXT DEFAULT 'Active',
            FOREIGN KEY (family_id) REFERENCES families(id) ON DELETE CASCADE
        )
    """)

    # ================= MEMBER TABLE =================
    # Members now belong to a household (guardian)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            household_id INTEGER NOT NULL,
            full_name TEXT NOT NULL,
            gender TEXT CHECK(gender IN ('Male', 'Female', 'Other')),
            date_of_birth TEXT,
            marital_status TEXT,
            anniversary_date TEXT,
            blood_group TEXT,
            contact_number TEXT,
            education TEXT,
            occupation TEXT,
            relation_to_guardian TEXT,
            baptism_date TEXT,
            baptism_place TEXT,
            death_date TEXT,
            photo TEXT,
            status TEXT DEFAULT 'Active',
            FOREIGN KEY (household_id) REFERENCES households(id) ON DELETE CASCADE
        )
    """)

    # ================= USERS TABLE =================
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            status TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()
