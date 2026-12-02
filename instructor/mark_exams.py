#!/usr/bin/env python3
"""mark_exams.py - mark every student's theory exam in one go (lecturer only).

The answer keys are NOT in this repository (students can read it). Keep the
*.key.json files you were given in a private folder, by default ~/exam-keys/.

Usage
  python3 instructor/mark_exams.py EXAM_ID                 fetch from students' GitHub repos (uses roster.py's token)
  python3 instructor/mark_exams.py EXAM_ID --folder DIR    mark answer files you downloaded into DIR
  options:  --keys DIR    where the keys are (default ~/exam-keys)
            --detail      show each student's wrong questions
            --all         also list students who haven't submitted (GitHub mode)

  EXAM_ID is, for example: ccna-lab05, ccna-lab10, aplus-lab05, aplus-lab10,
                           campusdb-mock1, campusdb-mock2

What you get
  * a class table: score /20, %, time used, when submitted, and a warning if a file
    was edited by hand after submission (the integrity stamp no longer matches);
  * question analysis: % correct per question and the wrong answer chosen most often,
    which shows you what to re-teach;
  * a CSV in your HOME folder (never inside the repository).
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def stamp(sheet):
    raw = json.dumps({"exam": sheet["exam"], "user": sheet["user"], "answers": sheet["answers"]}, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def load_key(exam_id, keys_dir):
    path = os.path.join(os.path.expanduser(keys_dir), f"{exam_id}.key.json")
    if not os.path.exists(path):
        sys.exit(f"No answer key at {path}.\nPut the private file {exam_id}.key.json there (never commit it to the repo).")
    return json.load(open(path))


def from_folder(exam_id, folder):
    sheets = []
    for f in glob.glob(os.path.join(os.path.expanduser(folder), "**", "*.json"), recursive=True):
        try:
            s = json.load(open(f))
        except (ValueError, OSError):
            continue
        if isinstance(s, dict) and s.get("exam") == exam_id and "answers" in s:
            s["_source"] = os.path.relpath(f, folder)
            sheets.append(s)
    return sheets, []


def from_github(exam_id):
    sys.path.insert(0, HERE)
    try:
        import roster
    except ImportError:
        sys.exit("GitHub mode needs instructor/roster.py. Use --folder instead.")
    me = roster.gh("/user")["login"]
    n = roster.accept_invitations()
    if n:
        print(f"Accepted {n} new student invitation(s).")
    sheets, missing = [], []
    for r in roster.student_repos(me):
        repo = r["full_name"]
        listing = roster.gh(f"/repos/{repo}/contents/my-work/exam") or []
        hit = [f for f in listing if isinstance(listing, list) and f["name"].startswith(exam_id + "_")
               and f["name"].endswith(".json")]
        if not hit:
            missing.append(r["owner"]["login"])
            continue
        try:
            s = json.loads(roster.gh(f"/repos/{repo}/contents/my-work/exam/{hit[0]['name']}", raw=True))
        except ValueError:
            missing.append(r["owner"]["login"] + " (unreadable file)")
            continue
        s["_source"] = repo
        s["_owner"] = r["owner"]["login"]
        sheets.append(s)
    return sheets, missing


def main():
    ap = argparse.ArgumentParser(description="Mark theory exams")
    ap.add_argument("exam_id")
    ap.add_argument("--folder")
    ap.add_argument("--keys", default="~/exam-keys")
    ap.add_argument("--detail", action="store_true")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()

    key = load_key(a.exam_id, a.keys)
    ans = key["answers"]
    total = len(ans)
    sheets, missing = from_folder(a.exam_id, a.folder) if a.folder else from_github(a.exam_id)
    if not sheets:
        sys.exit("No answer files found for " + a.exam_id)

    rows, per_q = [], {q: {"right": 0, "wrong": {}} for q in ans}
    for s in sheets:
        got = s.get("answers", {})
        right = [q for q in ans if got.get(q) == ans[q]]
        wrong = [q for q in ans if q in got and got[q] != ans[q]]
        blank = [q for q in ans if q not in got]
        for q in ans:
            if q in right:
                per_q[q]["right"] += 1
            elif q in got:
                per_q[q]["wrong"][got[q]] = per_q[q]["wrong"].get(got[q], 0) + 1
        notes = []
        if not s.get("submitted_at"):
            notes.append("NOT SUBMITTED (draft)")
        elif s.get("answers_stamp") != stamp(s):
            notes.append("EDITED AFTER SUBMIT")
        if s.get("version") != key.get("version"):
            notes.append(f"version {s.get('version')} vs key {key.get('version')}")
        if s.get("_owner") and s["_owner"].lower() != str(s.get("user", "")).lower():
            notes.append(f"file says user '{s.get('user')}'")
        if s.get("time_used_s", 0) > 60 * 60:
            notes.append("over time")
        rows.append({"student": s.get("_owner") or s.get("user", "?"), "score": len(right), "out_of": total,
                     "percent": round(100 * len(right) / total), "time_min": s.get("time_used_s", 0) // 60,
                     "submitted_at": s.get("submitted_at") or "", "wrong": " ".join(wrong),
                     "blank": " ".join(blank), "notes": "; ".join(notes), "source": s.get("_source", "")})
    rows.sort(key=lambda r: (-r["score"], r["student"].lower()))

    print(f"\n{key['title']}  ({a.exam_id}, key version {key.get('version')})\n")
    print(f"{'Student':22} {'Score':>7} {'%':>4} {'Mins':>5}  {'Submitted (UTC)':20} Notes")
    for r in rows:
        print(f"{r['student'][:22]:22} {r['score']:>3}/{total:<3} {r['percent']:>4} {r['time_min']:>5}  "
              f"{r['submitted_at']:20} {r['notes']}")
        if a.detail and (r["wrong"] or r["blank"]):
            print(f"{'':24}wrong: {r['wrong'] or '-'}   blank: {r['blank'] or '-'}")
    scores = [r["score"] for r in rows if "draft" not in r["notes"]]
    if scores:
        print(f"\nSubmitted: {len(scores)}   average {sum(scores) / len(scores):.1f}/{total}   "
              f"highest {max(scores)}   lowest {min(scores)}")
    if missing and a.all:
        print("No answer file yet: " + ", ".join(sorted(missing)))

    print("\nQuestion analysis (re-teach the red ones)")
    n = len(sheets)
    for q in sorted(ans, key=int):
        pct = round(100 * per_q[q]["right"] / n)
        common = max(per_q[q]["wrong"].items(), key=lambda kv: kv[1], default=None)
        flag = "\033[31m" if pct < 50 else ""
        trap = f"  most common wrong answer: {common[0]} ({common[1]})" if common else ""
        print(f"  {flag}Q{q:>2} {pct:>3}% correct\033[0m  {key.get('topics', {}).get(q, '')}{trap}")

    out = os.path.expanduser(f"~/exam-{a.exam_id}-results.csv")
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nCSV saved to {out}")


if __name__ == "__main__":
    main()
