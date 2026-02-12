import os
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox

DB_PATH = "database/church.db"

def restore_backup(root):
    file_path = filedialog.askopenfilename(
        title="Select Backup File",
        filetypes=[("SQLite DB", "*.db")]
    )

    if not file_path:
        return

    confirm = messagebox.askyesno(
        "Confirm Restore",
        "This will overwrite the current database.\n\nContinue?"
    )

    if not confirm:
        return

    try:
        # Close app safely
        root.destroy()

        shutil.copy(file_path, DB_PATH)

        messagebox.showinfo(
            "Restore Successful",
            "Backup restored successfully.\nPlease restart the application."
        )

    except Exception as e:
        messagebox.showerror("Restore Failed", str(e))
