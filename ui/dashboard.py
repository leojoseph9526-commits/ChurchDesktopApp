# import tkinter as tk
# from ui.family import family_screen
# from ui.members import member_screen

# def dashboard(root, role):
#     root.title("Church Management System")

#     tk.Label(root, text=f"Logged in as: {role}", font=("Arial", 12)).pack()

#     tk.Button(root, text="Families", command=lambda: family_screen(root)).pack(fill="x")
#     tk.Button(root, text="Members", command=lambda: member_screen(root)).pack(fill="x")

#     if role == "ADMIN":
#         tk.Button(root, text="Admin Panel", fg="red").pack(fill="x")
import tkinter as tk
from ui.family import family_screen
from ui.members import member_screen
from ui.admin_panel import admin_panel


def dashboard(root, role):
    root.title("Church Management System")
    root.geometry("300x300")

    tk.Label(root, text=f"Logged in as: {role}", font=("Arial", 12)).pack(pady=10)

    tk.Button(root, text="Families",
              command=lambda: family_screen(root)).pack(fill="x", padx=20, pady=5)

    tk.Button(root, text="Members",
              command=lambda: member_screen(root)).pack(fill="x", padx=20, pady=5)

    if role == "ADMIN":
        tk.Button(root, text="Admin Panel", fg="red",
                  command=lambda: admin_panel(root)
                  ).pack(fill="x", padx=20, pady=10)
