import tkinter as tk
from tkinter import messagebox
from database.db import connect
from datetime import date


def family_screen(root):
    win = tk.Toplevel(root)
    win.title("Family & Guardian Management")
    win.geometry("900x600")

    # ==================================================
    # TOP FRAME (2 COLUMNS)
    # ==================================================
    top_frame = tk.Frame(win)
    top_frame.pack(fill="x", padx=20, pady=10)

    # ==================================================
    # LEFT: ADD FAMILY
    # ==================================================
    family_frame = tk.LabelFrame(top_frame, text="Add Family", padx=15, pady=10)
    family_frame.pack(side="left", fill="both", expand=True, padx=10)

    tk.Label(family_frame, text="Family Name").grid(row=0, column=0, sticky="w")
    family_name_entry = tk.Entry(family_frame, width=35)
    family_name_entry.grid(row=0, column=1, pady=5)

    tk.Label(family_frame, text="Date of Join").grid(row=1, column=0, sticky="w")
    date_of_join_entry = tk.Entry(family_frame, width=35)
    date_of_join_entry.insert(0, str(date.today()))
    date_of_join_entry.grid(row=1, column=1, pady=5)

    tk.Label(family_frame, text="Transfer Status").grid(row=2, column=0, sticky="w")
    transfer_status_var = tk.StringVar(value="Active")
    tk.OptionMenu(
        family_frame,
        transfer_status_var,
        "Active", "Transferred"
    ).grid(row=2, column=1, sticky="w", pady=5)

    def save_family():
        name = family_name_entry.get().strip()
        doj = date_of_join_entry.get().strip()

        if not name:
            messagebox.showerror("Error", "Family name is required")
            return

        conn = connect()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO families (family_name, date_of_join, transfer_status)
            VALUES (?, ?, ?)
            """,
            (name, doj, transfer_status_var.get())
        )
        conn.commit()
        conn.close()

        family_name_entry.delete(0, tk.END)
        date_of_join_entry.delete(0, tk.END)
        date_of_join_entry.insert(0, str(date.today()))
        transfer_status_var.set("Active")

        load_families()
        messagebox.showinfo("Success", "Family added")

    tk.Button(
        family_frame,
        text="Save Family",
        width=20,
        command=save_family
    ).grid(row=3, column=0, columnspan=2, pady=10)

    # ==================================================
    # RIGHT: ADD GUARDIAN
    # ==================================================
    guardian_frame = tk.LabelFrame(top_frame, text="Add Guardian", padx=15, pady=10)
    guardian_frame.pack(side="right", fill="both", expand=True, padx=10)

    tk.Label(guardian_frame, text="Select Family").grid(row=0, column=0, sticky="w")
    selected_family = tk.StringVar()
    family_dropdown = tk.OptionMenu(guardian_frame, selected_family, "")
    family_dropdown.grid(row=0, column=1, sticky="w", pady=5)

    tk.Label(guardian_frame, text="Guardian Name").grid(row=1, column=0, sticky="w")
    guardian_entry = tk.Entry(guardian_frame, width=35)
    guardian_entry.grid(row=1, column=1, pady=5)

    tk.Label(guardian_frame, text="Contact Number").grid(row=2, column=0, sticky="w")
    contact_entry = tk.Entry(guardian_frame, width=35)
    contact_entry.grid(row=2, column=1, pady=5)

    tk.Label(guardian_frame, text="Address").grid(row=3, column=0, sticky="w")
    address_entry = tk.Entry(guardian_frame, width=35)
    address_entry.grid(row=3, column=1, pady=5)

    families = {}

    def load_families():
        families.clear()
        menu = family_dropdown["menu"]
        menu.delete(0, "end")

        conn = connect()
        cur = conn.cursor()
        cur.execute("SELECT id, family_name FROM families ORDER BY family_name")
        rows = cur.fetchall()
        conn.close()

        for fid, name in rows:
            families[name] = fid
            menu.add_command(
                label=name,
                command=lambda v=name: selected_family.set(v)
            )

        if rows:
            selected_family.set(rows[0][1])

        load_family_list()

    def save_guardian():
        fam = selected_family.get()
        name = guardian_entry.get().strip()

        if fam not in families:
            messagebox.showerror("Error", "Select a family")
            return

        if not name:
            messagebox.showerror("Error", "Guardian name required")
            return

        conn = connect()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO households (family_id, guardian_name, contact_number, address)
            VALUES (?, ?, ?, ?)
            """,
            (
                families[fam],
                name,
                contact_entry.get().strip(),
                address_entry.get().strip()
            )
        )
        conn.commit()
        conn.close()

        guardian_entry.delete(0, tk.END)
        contact_entry.delete(0, tk.END)
        address_entry.delete(0, tk.END)

        load_family_list()
        messagebox.showinfo("Success", "Guardian added")

    tk.Button(
        guardian_frame,
        text="Save Guardian",
        width=20,
        command=save_guardian
    ).grid(row=4, column=0, columnspan=2, pady=10)

    # ==================================================
    # FAMILY + GUARDIAN LIST
    # ==================================================
    list_frame = tk.LabelFrame(win, text="Families & Guardians", padx=10, pady=10)
    list_frame.pack(fill="both", expand=True, padx=20, pady=10)

    listbox = tk.Listbox(list_frame, font=("Consolas", 11))
    listbox.pack(fill="both", expand=True)

    def load_family_list():
        listbox.delete(0, tk.END)

        conn = connect()
        cur = conn.cursor()

        cur.execute("SELECT id, family_name FROM families ORDER BY family_name")
        for fid, fname in cur.fetchall():
            listbox.insert(tk.END, f"📁 {fname}")

            cur.execute(
                "SELECT guardian_name, contact_number FROM households WHERE family_id=?",
                (fid,)
            )
            guardians = cur.fetchall()

            if guardians:
                for g, c in guardians:
                    listbox.insert(
                        tk.END,
                        f"   └─ 👤 {g} ({c or 'No Contact'})"
                    )
            else:
                listbox.insert(tk.END, "   └─ No guardians")

        conn.close()

    load_families()
