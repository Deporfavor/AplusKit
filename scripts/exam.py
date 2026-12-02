#!/usr/bin/env python3
"""exam.py - answer a theory exam in the terminal, one question at a time.

    exam.py EXAM.json ANSWER_DIR USERNAME            open the exam (or the receipt, if submitted)
    exam.py EXAM.json ANSWER_DIR USERNAME --receipt  just print what you handed in

Think of it as an answer sheet that fills itself in: every key you press is saved
straight away, so a dropped connection never loses work. Re-run the same command
to carry on where you stopped.

Exit codes: 0 = saved and left, 10 = submitted just now, 1 = error.
The answer key is NOT in this kit; your lecturer marks the file you submit.
"""
import datetime as dt
import hashlib
import json
import os
import random
import shutil
import sys
import textwrap
import time

LETTERS = "ABCD"
B, DIM, RED, GRN, YEL, CYN, RST = "\033[1m", "\033[2m", "\033[31m", "\033[32m", "\033[33m", "\033[36m", "\033[0m"


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def width():
    return max(50, min(100, shutil.get_terminal_size((90, 24)).columns - 2))


def wrap(text, indent=""):
    return "\n".join(textwrap.wrap(text, width(), initial_indent=indent, subsequent_indent=indent))


def stamp(sheet):
    raw = json.dumps({"exam": sheet["exam"], "user": sheet["user"], "answers": sheet["answers"]}, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


class Exam:
    def __init__(self, exam_file, out_dir, user):
        self.ex = json.load(open(exam_file))
        self.qs = self.ex["questions"]
        self.user = user
        os.makedirs(out_dir, exist_ok=True)
        self.path = os.path.join(out_dir, f"{self.ex['exam']}_{user}.json")
        self.txt = self.path[:-5] + ".txt"
        if os.path.exists(self.path):
            self.s = json.load(open(self.path))
        else:
            self.s = {"exam": self.ex["exam"], "version": self.ex["version"], "title": self.ex["title"],
                      "user": user, "codespace": os.environ.get("CODESPACE_NAME", "local"),
                      "opened": [], "time_used_s": 0, "answers": {}, "flags": [],
                      "submitted_at": None, "answers_stamp": None}
        # Each student sees the options in their own order (stops "Q3 is B" whispers).
        # Answers are always stored in the lecturer's order, so marking is unaffected.
        rng = random.Random(f"{user.lower()}|{self.ex['exam']}")
        self.order = {}
        for q in self.qs:
            idx = list(range(len(q["options"])))
            if not q.get("fixed_order"):
                rng.shuffle(idx)
            self.order[q["n"]] = idx             # display position -> canonical index
        self.t0 = time.time()
        self.base_used = self.s.get("time_used_s", 0)

    # ------------------------------------------------------------ storage
    def used(self):
        return int(self.base_used + (time.time() - self.t0))

    def save(self):
        if not self.s["submitted_at"]:
            self.s["time_used_s"] = self.used()
        tmp = self.path + ".tmp"
        json.dump(self.s, open(tmp, "w"), indent=1)
        os.replace(tmp, self.path)
        self.write_receipt()

    def shown(self, n):
        """The letter this student SAW for their stored answer to question n (or '-')."""
        a = self.s["answers"].get(str(n))
        if not a:
            return "-"
        return LETTERS[self.order[n].index(LETTERS.index(a))]

    def write_receipt(self):
        lines = [self.ex["title"], f"Student: {self.user}",
                 f"Status: {'SUBMITTED ' + self.s['submitted_at'] if self.s['submitted_at'] else 'not submitted yet'}",
                 f"Time used: {self.used() // 60} min", f"Answered: {len(self.s['answers'])}/{len(self.qs)}", ""]
        for q in self.qs:
            a = self.s["answers"].get(str(q["n"]))
            text = q["options"][LETTERS.index(a)] if a else "(no answer)"
            lines.append(f"Q{q['n']:>2}: {self.shown(q['n'])}  {text}")
        if self.s["answers_stamp"]:
            lines += ["", f"Integrity stamp: {self.s['answers_stamp']}"]
        open(self.txt, "w").write("\n".join(lines) + "\n")

    # ------------------------------------------------------------ screens
    def header(self, n):
        mins = self.ex.get("minutes", 45)
        used = self.used()
        left = mins * 60 - used
        clock = f"{used // 60:02d}:{used % 60:02d} used of {mins}:00"
        if left <= 0:
            clock = f"{RED}{B}TIME IS UP - press s to submit{RST}"
        elif left <= 300:
            clock = f"{YEL}{clock} ({left // 60} min left){RST}"
        done = len(self.s["answers"])
        bar = "".join(GRN + "■" + RST if str(q["n"]) in self.s["answers"] else DIM + "□" + RST for q in self.qs)
        print("\033[2J\033[H", end="")
        print(f"{B}{self.ex['title']}{RST}")
        print(f"{self.user}  ·  Question {B}{n}{RST} of {len(self.qs)}  ·  answered {done}/{len(self.qs)}  ·  {clock}")
        print(bar)
        print(DIM + "─" * width() + RST)

    def show(self, n):
        q = self.qs[n - 1]
        self.header(n)
        flag = f"   {YEL}⚑ flagged{RST}" if n in self.s["flags"] else ""
        print(f"{CYN}{q['topic']}{RST}{flag}\n")
        print(wrap(q["scenario"]))
        print()
        print(B + wrap(q["question"]) + RST)
        print()
        mine = self.shown(n)
        for pos, ci in enumerate(self.order[n]):
            L = LETTERS[pos]
            mark = f"{GRN}{B}▶ {L}){RST} " if L == mine else f"  {L}) "
            body = wrap(q["options"][ci], "     ").lstrip()
            print(mark + (B + body + RST if L == mine else body))
        print()
        if mine != "-":
            print(f"   Your answer: {GRN}{B}{mine}{RST} (saved)")
        print(DIM + "─" * width() + RST)
        print(f"{B}a-d{RST} answer   {B}Enter{RST} next   {B}p{RST} previous   {B}7{RST} go to Q7   {B}f{RST} flag")
        print(f"{B}x{RST} clear answer   {B}r{RST} review all   {B}s{RST} submit   {B}q{RST} save & quit")

    def review(self):
        while True:
            self.header(0)
            print(f"{B}Review{RST}  (⚑ = flagged, - = not answered)\n")
            cells = []
            for q in self.qs:
                n = q["n"]
                a = self.shown(n)
                col = GRN if a != "-" else RED
                cells.append(f"Q{n:>2} {col}{B}{a}{RST}{YEL + ' ⚑' + RST if n in self.s['flags'] else '  '}")
            per = 5
            for i in range(0, len(cells), per):
                print("   " + "     ".join(cells[i:i + per]))
            missing = [str(q["n"]) for q in self.qs if str(q["n"]) not in self.s["answers"]]
            print()
            if missing:
                print(f"{RED}Not answered: {', '.join(missing)}{RST}")
            else:
                print(f"{GRN}Every question has an answer.{RST}")
            if self.s["flags"]:
                print(f"{YEL}Flagged to check: {', '.join(map(str, sorted(self.s['flags'])))}{RST}")
            print(f"\nType a question number to go there, {B}s{RST} to submit, or press Enter to go back.")
            c = ask()
            if c.isdigit() and 1 <= int(c) <= len(self.qs):
                return int(c)
            if c == "s":
                return "submit"
            if c in ("", "q", "r"):
                return None

    def submit(self):
        missing = [str(q["n"]) for q in self.qs if str(q["n"]) not in self.s["answers"]]
        self.header(0)
        print(f"{B}Hand in your answers{RST}\n")
        if missing:
            print(f"{RED}{len(missing)} question(s) have no answer: {', '.join(missing)}.{RST}")
            print("No marks are taken off for wrong answers, so it is worth guessing.\n")
        print("After you submit, you can no longer change your answers.")
        print(f"Type {B}SUBMIT{RST} (capitals) to hand in, or press Enter to go back.")
        if ask(raw=True) != "SUBMIT":
            return False
        self.s["time_used_s"] = self.used()
        self.s["submitted_at"] = now()
        self.s["answers_stamp"] = stamp(self.s)
        self.save()
        return True

    def receipt(self):
        print(open(self.txt).read() if os.path.exists(self.txt) else "No answers yet.")

    # ------------------------------------------------------------ main loop
    def run(self):
        if self.s["submitted_at"]:
            self.write_receipt()
            print(f"{GRN}{B}You already submitted this exam on {self.s['submitted_at']}.{RST}")
            print(f"Your receipt: {os.path.relpath(self.txt)}\n")
            self.receipt()
            return 0
        if not sys.stdin.isatty():
            print("This exam needs an interactive terminal. Open a terminal in the codespace and run the command there.")
            return 1
        self.s["opened"].append(now())
        self.save()
        first = [q["n"] for q in self.qs if str(q["n"]) not in self.s["answers"]]
        n = first[0] if first else 1
        intro(self)
        while True:
            self.show(n)
            c = ask()
            if len(c) == 1 and c in "abcd":
                pos = "abcd".index(c)
                self.s["answers"][str(n)] = LETTERS[self.order[n][pos]]
                self.save()
                if n < len(self.qs):
                    n += 1
                elif len(self.s["answers"]) == len(self.qs):
                    r = self.review()          # last question answered: show the summary
                    if r == "submit" and self.submit():
                        return self.done()
                    n = r if isinstance(r, int) else n
            elif c in ("x", "clear"):
                self.s["answers"].pop(str(n), None)
                self.save()
            elif c in ("", "n"):
                if n < len(self.qs):
                    n += 1
                else:
                    r = self.review()
                    if r == "submit" and self.submit():
                        return self.done()
                    n = r if isinstance(r, int) else n
            elif c in ("p", "b"):
                n = max(1, n - 1)
            elif c.isdigit():
                if 1 <= int(c) <= len(self.qs):
                    n = int(c)
            elif c == "f":
                if n in self.s["flags"]:
                    self.s["flags"].remove(n)
                else:
                    self.s["flags"].append(n)
                self.save()
            elif c == "r":
                r = self.review()
                if r == "submit" and self.submit():
                    return self.done()
                n = r if isinstance(r, int) else n
            elif c == "s":
                if self.submit():
                    return self.done()
            elif c in ("q", "quit", "exit"):
                self.save()
                print(f"\nSaved ({len(self.s['answers'])}/{len(self.qs)} answered). Run the same command again to carry on.")
                return 0

    def done(self):
        print("\033[2J\033[H", end="")
        print(f"{GRN}{B}Submitted.{RST} Well done.\n")
        self.receipt()
        return 10


def intro(e):
    e.header(1)
    print(f"""{B}How this works{RST}

  * {len(e.qs)} scenario questions, {e.ex.get('marks_each', 1)} mark each. Choose the ONE best answer.
  * Press the letter ({B}a{RST}, {B}b{RST}, {B}c{RST} or {B}d{RST}) and Enter. Your answer is saved at once and
    the next question appears.
  * Changed your mind? Go back with {B}p{RST} (or type the question number) and press another letter.
    {B}x{RST} clears an answer, {B}f{RST} flags a question to come back to.
  * {B}r{RST} shows all your answers on one screen. {B}s{RST} hands the exam in.
  * {B}q{RST} saves and leaves. Nothing is lost if the codespace disconnects: just run
    the same command again and you carry on where you stopped.
  * Your options are in a different order from your neighbour's, so compare
    nothing. The time limit is {e.ex.get('minutes', 45)} minutes; the clock keeps your time used.

Press Enter to start.""")
    ask()


def ask(raw=False):
    try:
        c = input(f"{B}> {RST}")
    except EOFError:
        return "q"
    return c.strip() if raw else c.strip().lower()


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 1
    e = Exam(sys.argv[1], sys.argv[2], sys.argv[3])
    if "--receipt" in sys.argv[4:]:
        e.write_receipt()
        e.receipt()
        return 0
    try:
        return e.run()
    except KeyboardInterrupt:
        e.save()
        print(f"\n\nSaved ({len(e.s['answers'])}/{len(e.qs)} answered). Run the same command again to carry on.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
