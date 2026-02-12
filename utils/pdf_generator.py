from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib import colors
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_DIR = os.path.join(BASE_DIR, "pdf_forms")
LOGO_PATH = os.path.join(BASE_DIR, "assets", "logo.jpeg")

os.makedirs(PDF_DIR, exist_ok=True)


# ======================================================
# COMMON LETTERHEAD
# ======================================================
def draw_letterhead(c, church_name):
    width, height = A4

    # --- Logo ---
    if os.path.exists(LOGO_PATH):
        c.drawImage(
            LOGO_PATH,
            2 * cm,
            height - 3.5 * cm,
            width=3 * cm,
            height=3 * cm,
            preserveAspectRatio=True,
            mask="auto"
        )
      
    # --- Church Name ---
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(width / 2, height - 2.5 * cm, church_name)

    # --- Divider Line ---
    c.setStrokeColor(colors.black)
    c.setLineWidth(1)
    c.line(2 * cm, height - 4 * cm, width - 2 * cm, height - 4 * cm)


# ======================================================
# MEMBER PDF (UNCHANGED LOGIC + HEADER)
# ======================================================
def generate_member_pdf(church_name, family, household, member):
    safe_name = member["full_name"].replace(" ", "_")
    file_path = os.path.join(PDF_DIR, f"{safe_name}.pdf")

    c = canvas.Canvas(file_path, pagesize=A4)
    width, height = A4

    draw_letterhead(c, church_name)

    y = height - 5.5 * cm

    c.setFont("Helvetica-Bold", 14)
    c.drawString(2 * cm, y, "Family Details")
    y -= 1.2 * cm

    c.setFont("Helvetica", 12)

    def line(label, value):
        nonlocal y
        c.drawString(2 * cm, y, f"{label}: {value or '—'}")
        y -= 1 * cm

    # -------- FAMILY + GUARDIAN --------
    line("Family Name", family["family_name"])
    line("Guardian", household["guardian_name"])
    line("Date of Join", family.get("date_of_join"))
    line("Transfer Status", family.get("transfer_status"))

    y -= 1 * cm
    c.setFont("Helvetica-Bold", 14)
    c.drawString(2 * cm, y, "Member Details")
    y -= 1.2 * cm
    c.setFont("Helvetica", 12)

    for key, label in [
        ("full_name", "Full Name"),
        ("gender", "Gender"),
        ("date_of_birth", "Date of Birth"),
        ("death_date", "Date of Death"),
        ("marital_status", "Marital Status"),
        ("blood_group", "Blood Group"),
        ("contact_number", "Contact Number"),
        ("relation_to_guardian", "Relation to Guardian"),
        ("baptism_date", "Baptism Date"),
        ("baptism_place", "Baptism Place"),
    ]:
        line(label, member.get(key))

    if member.get("photo") and os.path.exists(member["photo"]):
        c.drawImage(
            member["photo"],
            width - 6 * cm,
            height - 10 * cm,
            width=4 * cm,
            height=5 * cm,
            preserveAspectRatio=True
        )

    c.save()
    return file_path



# ======================================================
# COMBINED FAMILY PDF (MULTI-PAGE)
# ======================================================
def generate_family_pdf(church_name, family, households):
    safe_family = family["family_name"].replace(" ", "_")
    file_path = os.path.join(PDF_DIR, f"{safe_family}_Family.pdf")

    c = canvas.Canvas(file_path, pagesize=A4)
    width, height = A4

    # ---------- FAMILY SUMMARY PAGE ----------
    draw_letterhead(c, church_name)

    y = height - 5.5 * cm
    c.setFont("Helvetica-Bold", 15)
    c.drawString(2 * cm, y, "Family Overview")
    y -= 1.2 * cm

    c.setFont("Helvetica", 12)

    def line(label, value):
        nonlocal y
        c.drawString(2 * cm, y, f"{label}: {value or '—'}")
        y -= 1 * cm

    line("Family Name", family["family_name"])
    line("Date of Join", family["date_of_join"])
    line("Transfer Status", family["transfer_status"])
    line("Total Households", len(households))

    total_members = sum(len(h["members"]) for h in households)
    line("Total Members", total_members)

    c.showPage()

    # ---------- HOUSEHOLD + MEMBER PAGES ----------
    for household in households:
        draw_letterhead(c, church_name)

        y = height - 5.5 * cm
        c.setFont("Helvetica-Bold", 14)
        c.drawString(2 * cm, y, "Household Details")
        y -= 1.2 * cm

        c.setFont("Helvetica", 12)
        line("Guardian Name", household["guardian_name"])
        line("Contact Number", household.get("contact_number"))
        line("Address", household.get("address"))

        y -= 0.5 * cm
        c.setFont("Helvetica-Bold", 13)
        c.drawString(2 * cm, y, "Members")
        y -= 1 * cm
        c.setFont("Helvetica", 12)

        for member in household["members"]:
            c.drawString(
                2.5 * cm,
                y,
                f"- {member['full_name']} ({member.get('relation_to_guardian', '—')})"
            )
            y -= 0.8 * cm

            if y < 3 * cm:
                c.showPage()
                draw_letterhead(c, church_name)
                y = height - 5.5 * cm

        c.showPage()

    c.save()
    return file_path


def generate_household_pdf(church_name, family, guardian_name, members):
    safe_name = guardian_name.replace(" ", "_")
    file_path = os.path.join(PDF_DIR, f"{safe_name}_Household.pdf")

    c = canvas.Canvas(file_path, pagesize=A4)
    width, height = A4

    draw_letterhead(c, church_name)

    y = height - 5.5 * cm

    c.setFont("Helvetica-Bold", 15)
    c.drawString(2 * cm, y, "Household Details")
    y -= 1.2 * cm

    c.setFont("Helvetica", 12)
    c.drawString(2 * cm, y, f"Family: {family['family_name']}")
    y -= 1 * cm
    c.drawString(2 * cm, y, f"Guardian: {guardian_name}")
    y -= 1.5 * cm

    c.setFont("Helvetica-Bold", 14)
    c.drawString(2 * cm, y, "Members")
    y -= 1.2 * cm

    c.setFont("Helvetica", 12)

    for member in members:
        c.drawString(2 * cm, y, f"• {member['full_name']} ({member['relation_to_guardian']})")
        y -= 0.8 * cm

        if y < 3 * cm:
            c.showPage()
            draw_letterhead(c, church_name)
            y = height - 5 * cm

    c.save()
    return file_path


