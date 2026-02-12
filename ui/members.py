import tkinter as tk
from tkinter import filedialog, messagebox
from database.db import connect
import os, shutil


def member_screen(root):
    win = tk.Toplevel(root)
    win.title("Member Management")
    win.geometry("900x600")

    # Make grid stretch
    for i in range(6):
        win.grid_columnconfigure(i, weight=1)

    container = tk.Frame(win, padx=15, pady=15)
    container.pack(fill="both", expand=True)

    # ================= FAMILY + GUARDIAN =================
    tk.Label(container, text="Family").grid(row=0, column=0, sticky="w")
    family_var = tk.StringVar()
    family_menu = tk.OptionMenu(container, family_var, "")
    family_menu.grid(row=0, column=1, sticky="ew", padx=10)

    tk.Label(container, text="Guardian").grid(row=0, column=2, sticky="w")
    guardian_var = tk.StringVar()
    guardian_menu = tk.OptionMenu(container, guardian_var, "")
    guardian_menu.grid(row=0, column=3, sticky="ew", padx=10)

    families, guardians = {}, {}

    def load_families():
        menu = family_menu["menu"]
        menu.delete(0, "end")
        families.clear()

        conn = connect()
        cur = conn.cursor()
        cur.execute("SELECT id, family_name FROM families")

        for fid, name in cur.fetchall():
            families[name] = fid
            menu.add_command(label=name, command=lambda v=name: select_family(v))
        conn.close()

    def select_family(name):
        family_var.set(name)
        load_guardians(families[name])

    def load_guardians(fid):
        menu = guardian_menu["menu"]
        menu.delete(0, "end")
        guardians.clear()

        conn = connect()
        cur = conn.cursor()
        cur.execute("SELECT id, guardian_name FROM households WHERE family_id=?", (fid,))
        rows = cur.fetchall()
        conn.close()

        for gid, gname in rows:
            guardians[gname] = gid
            menu.add_command(label=gname, command=lambda v=gname: guardian_var.set(v))

        if rows:
            guardian_var.set(rows[0][1])

    load_families()

    # ================= MEMBER FIELDS =================
    fields = [
        ("Full Name", "entry"),
        ("Gender", "gender"),
        ("Date of Birth", "entry"),
        ("Date of Death", "entry"),
        ("Marital Status", "entry"),
        ("Anniversary Date", "entry"),
        ("Blood Group", "entry"),
        ("Contact Number", "entry"),
        ("Education", "entry"),
        ("Occupation", "entry"),
        ("Relation to Guardian", "entry"),
        ("Baptism Date", "entry"),
        ("Baptism Place", "entry")
    ]

    entries = {}
    row = 1
    col = 0

    for label, ftype in fields:
        tk.Label(container, text=label).grid(row=row, column=col, sticky="w", pady=8)

        if ftype == "gender":
            var = tk.StringVar(value="Male")
            tk.OptionMenu(container, var, "Male", "Female", "Other").grid(
                row=row, column=col + 1, sticky="ew", padx=5
            )
            entries[label] = var
        else:
            e = tk.Entry(container)
            e.grid(row=row, column=col + 1, sticky="ew", padx=5)
            entries[label] = e

        col += 2
        if col >= 6:
            col = 0
            row += 1

    # ================= PHOTO =================
    photo_path = {"path": ""}

    def choose_photo():
        file = filedialog.askopenfilename(filetypes=[("Images", "*.jpg *.png")])
        if file:
            os.makedirs("assets/photos", exist_ok=True)
            dest = os.path.join("assets/photos", os.path.basename(file))
            shutil.copy(file, dest)
            photo_path["path"] = dest
            messagebox.showinfo("Success", "Photo uploaded")

    tk.Button(container, text="Upload Photo", command=choose_photo)\
        .grid(row=row + 1, column=0, columnspan=3, pady=20, sticky="ew")

    # ================= SAVE =================
    def save_member():
        if not guardian_var.get():
            messagebox.showerror("Error", "Select guardian")
            return

        conn = connect()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO members
            (household_id, full_name, gender, date_of_birth, death_date, marital_status,
             anniversary_date, blood_group, contact_number, education,
             occupation, relation_to_guardian, baptism_date, baptism_place,
             photo, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            guardians[guardian_var.get()],
            entries["Full Name"].get(),
            entries["Gender"].get(),
            entries["Date of Birth"].get(),
            entries["Marital Status"].get(),
            entries["Anniversary Date"].get(),
            entries["Blood Group"].get(),
            entries["Contact Number"].get(),
            entries["Education"].get(),
            entries["Occupation"].get(),
            entries["Relation to Guardian"].get(),
            entries["Baptism Date"].get(),
            entries["Baptism Place"].get(),
            entries["Date of Death"].get(),
            photo_path["path"],
            "Active"
        ))

        conn.commit()
        conn.close()

        messagebox.showinfo("Success", "Member added")

    tk.Button(container, text="Save Member", bg="#2e7d32", fg="white", command=save_member)\
        .grid(row=row + 1, column=3, columnspan=3, pady=20, sticky="ew")
