import tkinter as tk
from tkinter import ttk
from database.db import connect


def church_tree_view(root):
    win = tk.Toplevel(root)
    win.title("Church → Family → Household → Members")
    win.geometry("700x550")

    # ================= SEARCH =================
    search_var = tk.StringVar()

    def refresh_tree(filter_text=""):
        tree.delete(*tree.get_children())
        filter_text = filter_text.lower().strip()

        church_node = tree.insert(
            "", "end",
            text="Your Church",
            open=True
        )

        conn = connect()
        cur = conn.cursor()

        # -------- Families --------
        cur.execute("""
            SELECT id, family_name
            FROM families
            ORDER BY family_name
        """)
        families = cur.fetchall()

        for family_id, family_name in families:
            family_match = filter_text in family_name.lower()
            family_node = None

            # -------- Households --------
            cur.execute("""
                SELECT id, guardian_name
                FROM households
                WHERE family_id=?
            """, (family_id,))
            households = cur.fetchall()

            for household_id, guardian_name in households:
                guardian_match = filter_text in guardian_name.lower()

                # -------- Members --------
                cur.execute("""
                    SELECT id, full_name
                    FROM members
                    WHERE household_id=?
                    ORDER BY full_name
                """, (household_id,))
                members = cur.fetchall()

                member_matches = [
                    (mid, mname)
                    for mid, mname in members
                    if filter_text in mname.lower()
                ]

                # Decide visibility
                show_branch = (
                    not filter_text or
                    family_match or
                    guardian_match or
                    member_matches
                )

                if not show_branch:
                    continue

                # ---- Insert FAMILY (once) ----
                if not family_node:
                    family_node = tree.insert(
                        church_node,
                        "end",
                        text=family_name,
                        open=True
                    )

                # ---- Insert HOUSEHOLD ----
                household_node = tree.insert(
                    family_node,
                    "end",
                    text=f"Household: {guardian_name}",
                    open=True
                )

                # ---- Insert MEMBERS ----
                for mid, member_name in members:
                    if filter_text and not (family_match or guardian_match):
                        if filter_text not in member_name.lower():
                            continue

                    tree.insert(
                        household_node,
                        "end",
                        text=member_name
                    )

        conn.close()

    def on_search(*_):
        refresh_tree(search_var.get())

    # ================= SEARCH BAR =================
    search_frame = tk.Frame(win)
    search_frame.pack(fill="x", padx=10, pady=6)

    tk.Label(search_frame, text="Search:").pack(side="left")
    tk.Entry(
        search_frame,
        textvariable=search_var
    ).pack(side="left", fill="x", expand=True, padx=6)

    search_var.trace_add("write", on_search)

    # ================= TREE =================
    tree = ttk.Treeview(win)
    tree.pack(fill="both", expand=True, padx=10, pady=10)

    tree.heading("#0", text="Church Structure", anchor="w")

    refresh_tree()
