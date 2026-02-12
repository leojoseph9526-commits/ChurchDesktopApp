import tkinter as tk
from tkinter import messagebox
from database.db import connect
from auth.auth_service import verify

def login(root, on_success):
    win = tk.Toplevel()
    win.title("Login")

    tk.Label(win, text="Username").pack()
    user = tk.Entry(win)
    user.pack()

    tk.Label(win, text="Password").pack()
    pwd = tk.Entry(win, show="*")
    pwd.pack()

    def submit():
        conn = connect()
        cur = conn.cursor()
        cur.execute(
            "SELECT password_hash, role FROM users WHERE username=? AND status='Active'",
            (user.get(),)
        )
        row = cur.fetchone()
        conn.close()

        if row and verify(pwd.get(), row[0]):
            win.destroy()
            on_success(row[1])
        else:
            messagebox.showerror("Error", "Invalid credentials")

    tk.Button(win, text="Login", command=submit).pack(pady=10)
