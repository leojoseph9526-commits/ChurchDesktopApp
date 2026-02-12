import os
import shutil
from datetime import datetime
from database.db import resource_path


def auto_backup():
    base_path = resource_path("")
    db_path = os.path.join(base_path, "database", "church.db")
    backup_dir = os.path.join(base_path, "backup")

    if not os.path.exists(db_path):
        return

    os.makedirs(backup_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_file = os.path.join(
        backup_dir, f"church_{timestamp}.db"
    )

    shutil.copy2(db_path, backup_file)

    # Keep only last 10 backups
    backups = sorted(
        [os.path.join(backup_dir, f) for f in os.listdir(backup_dir)],
        key=os.path.getmtime
    )

    for old in backups[:-10]:
        os.remove(old)
