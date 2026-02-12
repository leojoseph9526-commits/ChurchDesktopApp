import tkinter as tk
from tkinter import ttk, messagebox
from database.db import connect
from utils.pdf_generator import generate_member_pdf, generate_family_pdf, generate_household_pdf
from ui.church_tree import church_tree_view
from utils.restore_backup import restore_backup
from utils.import_family_csv import import_family_csv



def generate_member_pdf_by_id(member_id):
    conn = connect()
    cur = conn.cursor()

    # ---------- MEMBER ----------
    cur.execute("SELECT * FROM members WHERE id=?", (member_id,))
    member_row = cur.fetchone()
    member_cols = [c[0] for c in cur.description]
    member = dict(zip(member_cols, member_row))

    # ---------- HOUSEHOLD ----------
    cur.execute(
        "SELECT * FROM households WHERE id=?",
        (member["household_id"],)
    )
    household_row = cur.fetchone()
    household_cols = [c[0] for c in cur.description]
    household = dict(zip(household_cols, household_row))

    # ---------- FAMILY ----------
    cur.execute(
        "SELECT * FROM families WHERE id=?",
        (household["family_id"],)
    )
    family_row = cur.fetchone()
    family_cols = [c[0] for c in cur.description]
    family = dict(zip(family_cols, family_row))

    conn.close()

    path = generate_member_pdf(
    "Your Church Name",
    family,
    household,
    member
    )


    messagebox.showinfo("PDF Created", f"Saved to:\n{path}")



def generate_family_pdf_by_id(family_id):
    conn = connect()
    cur = conn.cursor()

    # ---------- FAMILY ----------
    cur.execute("""
        SELECT family_name, date_of_join, transfer_status
        FROM families
        WHERE id=?
    """, (family_id,))
    f = cur.fetchone()

    if not f:
        conn.close()
        messagebox.showerror("Error", "Family not found")
        return

    family = {
        "family_name": f[0],
        "date_of_join": f[1],
        "transfer_status": f[2]
    }

    # ---------- HOUSEHOLDS ----------
    cur.execute("""
        SELECT id, guardian_name, contact_number, address
        FROM households
        WHERE family_id=?
        ORDER BY guardian_name
    """, (family_id,))
    household_rows = cur.fetchall()

    households = []

    for hid, guardian_name, contact_number, address in household_rows:
        cur.execute("""
            SELECT
                full_name, gender, date_of_birth, marital_status,
                blood_group, contact_number, relation_to_guardian,
                baptism_date, baptism_place, photo
            FROM members
            WHERE household_id=?
            ORDER BY full_name
        """, (hid,))

        members = []
        for r in cur.fetchall():
            members.append({
                "full_name": r[0],
                "gender": r[1],
                "date_of_birth": r[2],
                "marital_status": r[3],
                "blood_group": r[4],
                "contact_number": r[5],
                "relation_to_guardian": r[6],
                "baptism_date": r[7],
                "baptism_place": r[8],
                "photo": r[9]
            })

        households.append({
            "guardian_name": guardian_name,
            "contact_number": contact_number,
            "address": address,
            "members": members
        })

    conn.close()

    if not households:
        messagebox.showwarning("No Data", "This family has no households")
        return

    # ---------- GENERATE PDF ----------
    path = generate_family_pdf("Your Church Name", family, households)
    messagebox.showinfo("PDF Generated", f"Saved at:\n{path}")




def admin_panel(root):
    win = tk.Toplevel(root)
    win.title("Admin Panel - Family & Members")
    win.geometry("750x500")

    tk.Label(win, text="Church → Family → Members",
             font=("Arial", 16)).pack(pady=10)

    # -------- SEARCH BAR --------
    search_frame = tk.Frame(win)
    search_frame.pack(fill="x", padx=10)

    tk.Label(search_frame, text="Search").pack(side="left")
    search_var = tk.StringVar()
    search_entry = tk.Entry(search_frame, textvariable=search_var, width=40)
    search_entry.pack(side="left", padx=5)

    tk.Label(search_frame, text="Type").pack(side="left", padx=5)
    search_type = tk.StringVar(value="All")
    tk.OptionMenu(search_frame, search_type,
                  "All", "Family", "Member").pack(side="left")

    # -------- TREE VIEW --------
    tree = ttk.Treeview(win)
    tree.pack(fill="both", expand=True, padx=10, pady=10)

    tree["columns"] = ("type", "id")
    tree.column("#0", width=280)
    tree.column("type", width=100)
    tree.column("id", width=0, stretch=False)

    tree.heading("#0", text="Name")
    tree.heading("type", text="Type")

    def load_tree(filter_text=""):
        tree.delete(*tree.get_children())
        filter_text = filter_text.lower().strip()

        conn = connect()
        cur = conn.cursor()

        cur.execute("SELECT id, family_name FROM families ORDER BY family_name")
        families = cur.fetchall()

        for fid, family_name in families:
            family_match = filter_text in family_name.lower()

            cur.execute("""
                SELECT id, guardian_name
                FROM households
                WHERE family_id=?
            """, (fid,))
            households = cur.fetchall()

            family_node = None

            for hid, guardian_name in households:
                guardian_match = filter_text in guardian_name.lower()

                cur.execute("""
                    SELECT id, full_name
                    FROM members
                    WHERE household_id=?
                """, (hid,))
                members = cur.fetchall()

                member_matches = [
                    (mid, mname)
                    for mid, mname in members
                    if filter_text in mname.lower()
                ]

                # 🔑 Decide if this branch should appear
                show_branch = (
                    not filter_text or
                    family_match or
                    guardian_match or
                    member_matches
                )

                if not show_branch:
                    continue

                # -------- INSERT FAMILY (ONCE) --------
                if not family_node:
                    family_node = tree.insert(
                        "",
                        "end",
                        text=family_name,
                        values=("Family", fid),
                        open=True
                    )

                # -------- INSERT GUARDIAN --------
                guardian_node = tree.insert(
                    family_node,
                    "end",
                    text=f"Household: {guardian_name}",
                    values=("Household", hid)
                )

                # -------- INSERT MEMBERS --------
                for mid, member_name in members:
                    # If searching member, only show matching member
                    if filter_text and not (family_match or guardian_match):
                        if filter_text not in member_name.lower():
                            continue

                    tree.insert(
                        guardian_node,
                        "end",
                        text=member_name,
                        values=("Member", mid)
                    )

        conn.close()


    load_tree()

    def on_tree_double_click(event):
        selected = tree.focus()
        if not selected:
            return

        item = tree.item(selected)
        values = item.get("values", [])

        if not values:
            return

        node_type = values[0]

        if node_type == "Member":
            member_id = values[1]
            open_member_preview(member_id)
    
    tree.bind("<Double-1>", on_tree_double_click)



    def perform_search(*args):
        load_tree(search_var.get())

    search_entry.bind("<KeyRelease>", perform_search)

    # -------- ACTION BUTTONS --------
    btn_frame = tk.Frame(win)
    btn_frame.pack(pady=10)

    def edit_member():
        selected = tree.focus()
        if not selected:
            messagebox.showerror("Error", "Select a member")
            return

        item = tree.item(selected)
        if item["values"][0] != "Member":
            messagebox.showerror("Error", "Select a member, not family")
            return

        open_edit_window(item["values"][1])

    def generate_pdf_from_selection():
        selected = tree.focus()
        if not selected:
            messagebox.showwarning("Select", "Select a family, household, or member")
            return

        item = tree.item(selected)
        values = item["values"]

        node_type = values[0]
        print(values)

        if node_type == "Member":
            member_id = values[1]
            generate_member_pdf_by_id(member_id)

        elif node_type == "Household":
            household_id = values[1]
            generate_household_pdf_by_id(household_id)

        elif node_type == "Family":
            family_id = values[1]
            generate_family_pdf_by_id(family_id)

        else:
            messagebox.showerror("Error", "Unknown selection type")
    
    def generate_household_pdf_by_id(household_id):
        conn = connect()
        cur = conn.cursor()

        # --- Household + Family ---
        cur.execute("""
            SELECT h.guardian_name, f.family_name, f.date_of_join, f.transfer_status
            FROM households h
            JOIN families f ON h.family_id = f.id
            WHERE h.id=?
        """, (household_id,))
        row = cur.fetchone()

        if not row:
            conn.close()
            messagebox.showerror("Error", "Household not found")
            return

        guardian_name = row[0]   # ✅ STRING
        family = {
            "family_name": row[1],
            "date_of_join": row[2],
            "transfer_status": row[3]
        }

        # --- Members ---
        cur.execute("""
            SELECT
                full_name, gender, date_of_birth, marital_status,
                blood_group, contact_number, relation_to_guardian,
                baptism_date, baptism_place, photo
            FROM members
            WHERE household_id=?
            ORDER BY full_name
        """, (household_id,))

        members = []
        for r in cur.fetchall():
            members.append({
                "full_name": r[0],
                "gender": r[1],
                "date_of_birth": r[2],
                "marital_status": r[3],
                "blood_group": r[4],
                "contact_number": r[5],
                "relation_to_guardian": r[6],
                "baptism_date": r[7],
                "baptism_place": r[8],
                "photo": r[9]
            })

        conn.close()

        path = generate_household_pdf(
            "Your Church Name",
            family,
            guardian_name,   # ✅ STRING, not dict
            members
        )

        messagebox.showinfo("PDF Generated", f"Saved at:\n{path}")





    def delete_selected():
        
        selected = tree.focus()
        if not selected:
            return

        typ, id_ = tree.item(selected)["values"]

        table = {
            "Family": "families",
            "Guardian": "households",
            "Member": "members"
        }[typ]

        if not messagebox.askyesno("Confirm", f"Delete {typ}?"):
            return

        conn = connect()
        conn.execute(f"DELETE FROM {table} WHERE id=?", (id_,))
        conn.commit()
        conn.close()

        load_tree()


    action_frame = tk.Frame(win)
    action_frame.pack(pady=10)


    action_frame = tk.Frame(win)
    action_frame.pack(pady=15)

    buttons = [
        ("Edit Member", edit_member, None, None),
        ("Delete", delete_selected, None, "red"),
        ("Generate PDF", generate_pdf_from_selection, None, None),
        ("Church Tree View", lambda: church_tree_view(root), None, None),
        ("Restore Backup", lambda: restore_backup(root), "#c0392b", "white"),
        ("Import Family Data (CSV + Photos)", lambda: import_family_csv(root), "#16a085", "white"),
    ]

    MAX_COLS = 3   # 👈 how many buttons per row

    row = 0
    col = 0

    for text, cmd, bg, fg in buttons:
        btn = tk.Button(
            action_frame,
            text=text,
            width=30,
            command=cmd,
            bg=bg,
            fg=fg
        )
        btn.grid(row=row, column=col, padx=10, pady=8, sticky="w")

        col += 1
        if col >= MAX_COLS:
            col = 0
            row += 1

def open_member_preview(member_id):
    import tkinter as tk
    from tkinter import messagebox
    import os
    from PIL import Image, ImageTk
    from database.db import connect

    win = tk.Toplevel()
    win.title("Member Preview")
    win.geometry("760x540")
    win.configure(bg="#f4f6f8")
    win.resizable(False, False)

    # ================= DATABASE =================
    conn = connect()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            m.full_name,
            m.gender,
            m.date_of_birth,
            m.marital_status,
            m.blood_group,
            m.contact_number,
            m.relation_to_guardian,
            m.baptism_date,
            m.baptism_place,
            m.photo,
            m.death_date,
            h.guardian_name,
            f.family_name
        FROM members m
        JOIN households h ON m.household_id = h.id
        JOIN families f ON h.family_id = f.id
        WHERE m.id=?
    """, (member_id,))

    row = cur.fetchone()
    conn.close()

    if not row:
        messagebox.showerror("Error", "Member not found")
        win.destroy()
        return

    columns = [
        "full_name",
        "gender",
        "date_of_birth",
        "marital_status",
        "blood_group",
        "contact_number",
        "relation_to_guardian",
        "baptism_date",
        "baptism_place",
        "photo",
        "death_date",
        "guardian_name",
        "family_name"
    ]

    data = dict(zip(columns, row))

    # ================= MAIN CARD =================
    card = tk.Frame(win, bg="white", bd=1, relief="solid")
    card.pack(fill="both", expand=True, padx=20, pady=20)

    # ================= HEADER =================
    header = tk.Frame(card, bg="#2c3e50")
    header.pack(fill="x")

    tk.Label(
        header,
        text=data["full_name"],
        font=("Segoe UI", 16, "bold"),
        bg="#2c3e50",
        fg="white",
        pady=12
    ).pack(anchor="w", padx=18)

    # ================= CONTENT =================
    content = tk.Frame(card, bg="white")
    content.pack(fill="both", expand=True, padx=20, pady=15)

    # ---------- LEFT: PHOTO ----------
    left = tk.Frame(content, bg="white")
    left.grid(row=0, column=0, rowspan=2, sticky="n")

    # FIXED SIZE PHOTO CONTAINER
    photo_container = tk.Frame(
        left,
        width=140,
        height=140,
        bg="#ecf0f1"
    )
    photo_container.pack(pady=5)
    photo_container.pack_propagate(False)  # 🔑 VERY IMPORTANT

    photo_box = tk.Label(photo_container, bg="#ecf0f1")
    photo_box.pack(fill="both", expand=True)

    if row[9] and os.path.exists(row[9]):
        img = Image.open(row[9])
        img.thumbnail((140, 140))
        img_tk = ImageTk.PhotoImage(img)
        photo_box.config(image=img_tk)
        photo_box.image = img_tk
    else:
        photo_box.config(
            text="No Photo",
            font=("Segoe UI", 10),
            fg="#7f8c8d"
        )


    tk.Label(
        left,
        text=f"Family: {data['family_name']}",
        bg="white",
        font=("Segoe UI", 10)
    ).pack(pady=(10, 2))

    tk.Label(
        left,
        text=f"Guardian: {data['guardian_name']}",
        bg="white",
        font=("Segoe UI", 10)
    ).pack()

    # ---------- RIGHT (DETAILS) ----------
    right = tk.Frame(content, bg="white")
    right.grid(row=0, column=1, sticky="nw", padx=30)

    def info(label, value, r, c):
        tk.Label(
            right,
            text=label,
            font=("Segoe UI", 10, "bold"),
            bg="white"
        ).grid(row=r, column=c, sticky="w", pady=6)

        tk.Label(
            right,
            text=value if value else "-",
            font=("Segoe UI", 10),
            bg="white"
        ).grid(row=r, column=c + 1, sticky="w", pady=6, padx=10)

    info("Gender", data["gender"], 0, 0)
    info("DOB", data["date_of_birth"], 1, 0)
    info("Marital Status", data["marital_status"], 2, 0)
    info("Blood Group", data["blood_group"], 3, 0)
    info("DOD", data["death_date"], 4, 0)

    info("Contact", data["contact_number"], 0, 2)
    info("Relation", data["relation_to_guardian"], 1, 2)
    info("Baptism Date", data["baptism_date"], 2, 2)
    info("Baptism Place", data["baptism_place"], 3, 2)

    # ================= CERTIFICATES =================
    cert_frame = tk.Frame(card, bg="#f4f6f8")
    cert_frame.pack(fill="x", pady=15)

    tk.Label(
        cert_frame,
        text="Certificates",
        font=("Segoe UI", 11, "bold"),
        bg="#f4f6f8"
    ).pack(anchor="w", padx=15, pady=(5, 10))

    btns = tk.Frame(cert_frame, bg="#f4f6f8")
    btns.pack()

    tk.Button(
        btns,
        text="🕊 Baptism Certificate",
        width=24,
        command=lambda: generate_baptism_certificate(member_id)
    ).grid(row=0, column=0, padx=8)

    tk.Button(
        btns,
        text="💍 Wedding Certificate",
        width=24,
        command=lambda: generate_wedding_certificate(member_id)
    ).grid(row=0, column=1, padx=8)

    death_btn = tk.Button(
        btns,
        text="⚰ Death Certificate",
        width=24,
        command=lambda: generate_death_certificate(member_id),
        state="normal" if data.get("death_date") else "disabled"
    )
    death_btn.grid(row=0, column=2, padx=8)




def generate_baptism_certificate(member_id):
    messagebox.showinfo(
        "Baptism Certificate",
        f"Baptism Certificate generation for Member ID {member_id}"
    )


def generate_wedding_certificate(member_id):
    messagebox.showinfo(
        "Wedding Certificate",
        f"Wedding Certificate generation for Member ID {member_id}"
    )


def generate_death_certificate(member_id):
    messagebox.showinfo(
        "Death Certificate",
        f"Death Certificate generation for Member ID {member_id}"
    )






# -------- EDIT MEMBER WINDOW --------
def open_edit_window(member_id):
    import os, shutil
    from PIL import Image, ImageTk
    import tkinter as tk
    from tkinter import messagebox, filedialog
    from database.db import connect

    edit = tk.Toplevel()
    edit.title("Edit Member")
    edit.geometry("700x650")

    # -------- Scrollable canvas/frame --------
    canvas = tk.Canvas(edit)
    scrollbar = tk.Scrollbar(edit, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas)

    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    # -------- FETCH MEMBER DATA --------
    conn = connect()
    cur = conn.cursor()
    cur.execute("""
    SELECT
        full_name,
        gender,
        date_of_birth,
        death_date,
        marital_status,
        anniversary_date,
        blood_group,
        contact_number,
        education,
        occupation,
        relation_to_guardian,
        baptism_date,
        baptism_place,
        photo,
        status
    FROM members
    WHERE id=?
    """, (member_id,))

    cols = [c[0] for c in cur.description]
    data = dict(zip(cols, cur.fetchone()))

    conn.close()

    if not data:
        messagebox.showerror("Error", "Member not found")
        edit.destroy()
        return

    # -------- Helper for Entry fields --------
    def add_label_entry(parent, label_text, value=""):
        tk.Label(parent, text=label_text, width=18, anchor="w").pack(side="left", padx=5)
        entry = tk.Entry(parent, width=30)
        entry.insert(0, value or "")
        entry.pack(side="left", padx=5)
        return entry

    fields = [
    ("Full Name", "full_name"),
    ("Gender", "gender"),
    ("Date of Birth", "date_of_birth"),
    ("Date of Death", "death_date"),
    ("Marital Status", "marital_status"),
    ("Anniversary Date", "anniversary_date"),
    ("Blood Group", "blood_group"),
    ("Contact Number", "contact_number"),
    ("Education", "education"),
    ("Occupation", "occupation"),
    ("Relation to Guardian", "relation_to_guardian"),
    ("Baptism Date", "baptism_date"),
    ("Baptism Place", "baptism_place"),
]


    entries = {}
    gender_var = None

    row = 0
    i = 0

    while i < len(fields):
        row_frame = tk.Frame(scrollable_frame)
        row_frame.grid(row=row, column=0, columnspan=2, sticky="w", pady=5)

        # ----- FIELD 1 -----
        label1, key1 = fields[i]
        val1 = data.get(key1, "")

        if label1 == "Gender":
            gender_var = tk.StringVar(value=val1 or "Male")
            tk.Label(row_frame, text="Gender", width=18, anchor="w").pack(side="left", padx=5)
            tk.OptionMenu(row_frame, gender_var, "Male", "Female", "Other").pack(side="left", padx=5)
        else:
            entries[label1] = add_label_entry(row_frame, label1, val1)

        # ----- FIELD 2 -----
        if i + 1 < len(fields):
            label2, key2 = fields[i + 1]
            val2 = data.get(key2, "")

            if label2 == "Gender":
                gender_var = tk.StringVar(value=val2 or "Male")
                tk.Label(row_frame, text="Gender", width=18, anchor="w").pack(side="left", padx=5)
                tk.OptionMenu(row_frame, gender_var, "Male", "Female", "Other").pack(side="left", padx=5)
            else:
                entries[label2] = add_label_entry(row_frame, label2, val2)

        i += 2
        row += 1

    # -------- PHOTO PREVIEW --------
    photo_label = tk.Label(scrollable_frame)
    photo_label.grid(row=row, column=0, columnspan=2, pady=10)

    current_photo = {"path": data.get("photo")}


    def load_photo(path):
        if path and os.path.exists(path):
            img = Image.open(path)
            img.thumbnail((120, 120))
            img_tk = ImageTk.PhotoImage(img)
            photo_label.config(image=img_tk, text="")
            photo_label.image = img_tk
        else:
            photo_label.config(text="No Photo", image="")

    load_photo(current_photo["path"])

    def change_photo():
        file = filedialog.askopenfilename(
            filetypes=[("Image Files", "*.jpg *.png")]
        )
        if file:
            os.makedirs("assets/photos", exist_ok=True)
            new_path = os.path.join("assets/photos", os.path.basename(file))
            shutil.copy(file, new_path)
            current_photo["path"] = new_path
            load_photo(new_path)

    tk.Button(
        scrollable_frame,
        text="Change Photo",
        command=change_photo
    ).grid(row=row + 1, column=0, columnspan=2, pady=5)

    # -------- STATUS FIELD --------
    status_frame = tk.Frame(scrollable_frame)
    status_frame.grid(row=row + 2, column=0, columnspan=2, sticky="w", pady=10)

    tk.Label(status_frame, text="Status", width=18, anchor="w").pack(side="left", padx=5)

    status_var = tk.StringVar(value=data.get("status") or "Active")
    tk.OptionMenu(
        status_frame,
        status_var,
        "Active",
        "Inactive"
    ).pack(side="left", padx=5)

    # -------- SAVE --------
    def save():
        try:
            conn = connect()
            cur = conn.cursor()
            cur.execute("""
                UPDATE members
                SET full_name=?, gender=?, date_of_birth=?, death_date=?, marital_status=?, anniversary_date=?,
                    blood_group=?, contact_number=?, education=?, occupation=?, relation_to_guardian=?,
                    baptism_date=?, baptism_place=?, photo=?, status=?
                WHERE id=?
            """, (
                entries["Full Name"].get().strip(),
                gender_var.get(),
                entries["Date of Birth"].get().strip(),
                entries["Date of Death"].get().strip(),
                entries["Marital Status"].get().strip(),
                entries["Anniversary Date"].get().strip(),
                entries["Blood Group"].get().strip(),
                entries["Contact Number"].get().strip(),
                entries["Education"].get().strip(),
                entries["Occupation"].get().strip(),
                entries["Relation to Guardian"].get().strip(),
                entries["Baptism Date"].get().strip(),
                entries["Baptism Place"].get().strip(),
                current_photo["path"],
                status_var.get(),
                member_id
            ))
            conn.commit()
            conn.close()

            messagebox.showinfo("Saved", "Member updated successfully")
            edit.destroy()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save member: {e}")

    tk.Button(
        scrollable_frame,
        text="Save Changes",
        width=20,
        command=save
    ).grid(row=row + 3, column=0, columnspan=2, pady=20)
