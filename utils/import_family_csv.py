import csv
import os
from tkinter import filedialog, messagebox
from database.db import connect

PHOTO_DIR = "photos"


def import_family_csv(root):
    csv_path = filedialog.askopenfilename(
        title="Select Google Form CSV File",
        filetypes=[("CSV Files", "*.csv")]
    )
    if not csv_path:
        return

    conn = connect()
    cur = conn.cursor()

    os.makedirs(PHOTO_DIR, exist_ok=True)

    try:
        with open(csv_path, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for raw_row in reader:
                # -------- normalize headers & values --------
                row = {
                    k.strip(): (v.strip() if v else "")
                    for k, v in raw_row.items()
                }

                # ================= FAMILY =================
                family_name = row.get("Family Name", "")
                date_of_join = row.get("Date of Join", "")
                transfer_status = row.get("Transfer Status", "Active")

                if not family_name:
                    continue

                cur.execute(
                    "SELECT id FROM families WHERE family_name=?",
                    (family_name,)
                )
                result = cur.fetchone()

                if result:
                    family_id = result[0]
                else:
                    cur.execute(
                        """
                        INSERT INTO families
                        (family_name, date_of_join, transfer_status)
                        VALUES (?, ?, ?)
                        """,
                        (family_name, date_of_join, transfer_status)
                    )
                    family_id = cur.lastrowid

                # ================= HOUSEHOLD =================
                guardian_name = row.get("Guardian Name", "")
                if not guardian_name:
                    guardian_name = "Unknown Guardian"

                cur.execute(
                    """
                    SELECT id FROM households
                    WHERE family_id=? AND guardian_name=?
                    """,
                    (family_id, guardian_name)
                )
                h = cur.fetchone()

                if h:
                    household_id = h[0]
                else:
                    cur.execute(
                        """
                        INSERT INTO households
                        (family_id, guardian_name)
                        VALUES (?, ?)
                        """,
                        (family_id, guardian_name)
                    )
                    household_id = cur.lastrowid

                # ================= MEMBERS =================
                for key in row.keys():
                    if not key.startswith("Member Full Name"):
                        continue

                    suffix = key.replace("Member Full Name", "").strip()

                    full_name = row.get(key, "")
                    if not full_name:
                        continue

                    gender = row.get(f"Gender{suffix}", "")
                    dob = row.get(f"Date of Birth{suffix}", "")
                    dod = row.get(f"Date of Death{suffix}", "")
                    marital = row.get(f"Marital Status{suffix}", "")
                    anniversary = row.get(f"Anniversary Date{suffix}", "")
                    blood = row.get(f"Blood Group{suffix}", "")
                    contact = row.get(f"Member Contact Number{suffix}", "")
                    education = row.get(f"Education{suffix}", "")
                    occupation = row.get(f"Occupation{suffix}", "")
                    relation = row.get(f"Relation to Guardian{suffix}", "")
                    baptism_date = row.get(f"Baptism Date{suffix}", "")
                    baptism_place = row.get(f"Baptism Place{suffix}", "")

                    cur.execute(
                        """
                        INSERT INTO members (
                            household_id,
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
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            household_id,
                            full_name,
                            gender,
                            dob,
                            dod,
                            marital,
                            anniversary,
                            blood,
                            contact,
                            education,
                            occupation,
                            relation,
                            baptism_date,
                            baptism_place,
                            "",
                            "Active"
                        )
                    )

        conn.commit()
        messagebox.showinfo(
            "Import Complete",
            "Families, households, and members imported successfully."
        )

    except Exception as e:
        conn.rollback()
        messagebox.showerror("Import Failed", str(e))

    finally:
        conn.close()
