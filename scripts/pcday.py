#!/usr/bin/env python3
"""pcday - the backup lab's calendar.

Analogy: a time machine for the Finance office. Each "day", staff change some files.
You take backups at the end of each day, then on Thursday disaster strikes.

  pcday             which day it is and what you should do
  pcday next        go home, come back tomorrow (the files change overnight)
"""
import json
import os
import shutil
import sys

DATA = "/srv/finance"
STATE = "/var/lib/aplus/backup/day.json"
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday"]
TODO = {
    "Monday": "End of Monday: take a FULL backup (level 0) into /backup.",
    "Tuesday": "End of Tuesday: take an INCREMENTAL backup (only what changed since Monday's backup).",
    "Wednesday": "End of Wednesday: take another INCREMENTAL backup, then copy all backups off-site.",
    "Thursday": "Thursday 08:15: Finance calls. The payroll folder is gone and the budget won't open. Restore to Wednesday evening.",
}


def write(path, text):
    """Write a file, creating its folder."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)


def change(day, base=DATA):
    if day == "Tuesday":
        write(f"{base}/budget/budget-2026.csv", "line,amount\nsalaries,412000\nutilities,38500\nIT,61250\ntravel,14400\n")
        write(f"{base}/reports/weekly-tue.txt", "Tuesday cash position: GHS 1,284,300\n")
    elif day == "Wednesday":
        write(f"{base}/reports/weekly-wed.txt", "Wednesday cash position: GHS 1,301,950\n")
        write(f"{base}/payroll/payroll-2026-11.csv", "staff,net\nA001,6120\nA002,5480\nA003,7310\nA004,4990\nA005,5655\n")
        os.remove(f"{base}/reports/draft-old.txt")
        write(f"{base}/budget/notes.txt", "Budget revised Wednesday after the council meeting.\n")
    elif day == "Thursday":
        shutil.rmtree(f"{base}/payroll", ignore_errors=True)
        with open(f"{base}/budget/budget-2026.csv", "wb") as fh:
            fh.write(os.urandom(300))                  # "corrupted"


def main(argv):
    if os.geteuid() != 0:
        os.execvp("sudo", ["sudo", "-E", sys.executable, os.path.realpath(__file__)] + argv[1:])
    try:
        st = json.load(open(STATE))
    except (OSError, ValueError):
        print("pcday: no backup lab is running (labctl start-lab 9)")
        return 1
    if len(argv) > 1 and argv[1] == "next":
        i = DAYS.index(st["day"])
        if i == len(DAYS) - 1:
            print("It's already Thursday. Time to restore!")
            return 0
        st["day"] = DAYS[i + 1]
        change(st["day"])
        st.setdefault("history", []).append(st["day"])
        json.dump(st, open(STATE, "w"))
        print(f"...a night passes... Good morning, it's {st['day']}.")
    print(f"Today is {st['day']}. {TODO[st['day']]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
