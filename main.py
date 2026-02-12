import tkinter as tk
from database.db import init_db, connect
from auth.login import login
from ui.dashboard import dashboard
from auth.auth_service import hash_password
from utils.backup import auto_backup

def create_admin():
    conn = connect()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO users (username,password_hash,role,status) VALUES (?,?,?,?)",
            ("admin", hash_password("admin123"), "ADMIN", "Active")
        )
    conn.commit()
    conn.close()

root = tk.Tk()
root.withdraw()

init_db()
auto_backup()
create_admin()

def start(role):
    root.deiconify()
    dashboard(root, role)

login(root, start)
root.mainloop()
