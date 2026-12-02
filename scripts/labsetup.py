#!/usr/bin/env python3
"""labsetup - sets the stage for each A+ lab (run as root; labctl calls it).

Analogy: the stage crew before a play. Lab 4 needs blank disks on the bench, lab 8
needs an infected laptop, lab 9 needs a Finance office full of files. labsetup puts
the right props out, and clears them away before the next lab.

  labsetup.py up N        clear everything, then build lab N
  labsetup.py resume N    after a codespace restart: bring lab N back
  labsetup.py save N      save device configs (network labs)
  labsetup.py down        clear everything
"""
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
HOME = os.environ.get("APLUS_HOME") or os.environ.get("CCNA_HOME") or os.path.dirname(HERE)
VAR = "/var/lib/aplus"
KIT_USERS = ["efua", "intern", "kwesi", "abena", "amina", "yaw"]
KIT_GROUPS = ["accounts", "hr"]
KIT_DIRS = ["/srv/finance", "/srv/accounts", "/srv/shared", "/backup", "/backup-offsite", f"{VAR}/sec",
            f"{VAR}/backup", f"{VAR}/os", "/usr/local/lib/.kcache", "/var/log/aplus", "/opt/reports"]
KIT_CRON = ["/etc/cron.d/efua-svc", "/etc/cron.d/sys-health"]
HOSTS_BAD = ("mybank.example",)


def run(cmd, check=False, input=None, **kw):
    p = subprocess.run(cmd, capture_output=True, text=True, input=input, **kw)
    if check and p.returncode != 0:
        raise SystemExit(f"labsetup: {' '.join(cmd)} failed: {p.stderr.strip()}")
    return p


def spawn(cmd, user=None):
    """Start a background program as `user` (no helper process left behind)."""
    kw = {}
    if user:
        import pwd
        pw = pwd.getpwnam(user)
        kw = {"user": pw.pw_uid, "group": pw.pw_gid, "extra_groups": [],
              "env": {"HOME": pw.pw_dir, "USER": user, "PATH": "/usr/local/bin:/usr/bin:/bin"},
              "cwd": pw.pw_dir if os.path.isdir(pw.pw_dir) else "/"}
    subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True, **kw)


def scenario(n):
    return json.load(open(os.path.join(HOME, "scenarios", f"lab{int(n):02d}.json")))


def owner():
    st = os.stat(HOME)
    return st.st_uid, st.st_gid


def chown_tree(path):
    uid, gid = owner()
    for root, dirs, files in os.walk(path):
        for p in [root] + [os.path.join(root, f) for f in files]:
            try:
                os.chown(p, uid, gid)
            except OSError:
                pass


def write(path, text, mode=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)
    if mode:
        os.chmod(path, mode)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def useradd(name, groups=()):
    run(["useradd", "-m", "-s", "/bin/bash", name])
    for g in groups:
        run(["groupadd", "-f", g])
        run(["usermod", "-aG", g, name])


# =========================================================================== teardown
def down():
    subprocess.run([sys.executable, os.path.join(HERE, "netlab.py"), "down"], capture_output=True)
    subprocess.run([sys.executable, os.path.join(HERE, "disklab.py"), "destroy"], capture_output=True)
    for f in KIT_CRON:
        if os.path.exists(f):
            os.remove(f)
    for u in KIT_USERS:
        run(["pkill", "-9", "-u", u])
    run(["pkill", "-9", "-f", "kcached"])
    run(["pkill", "-9", "-f", "report-gen"])
    for u in KIT_USERS:
        run(["userdel", "-r", "-f", u])
    for g in KIT_GROUPS:
        run(["groupdel", g])
    for d in KIT_DIRS:
        shutil.rmtree(d, ignore_errors=True)
    try:
        lines = open("/etc/hosts").read().splitlines(True)
        keep = [l for l in lines if not any(b in l for b in HOSTS_BAD)]
        if keep != lines:
            open("/etc/hosts", "w").writelines(keep)
    except OSError:
        pass
    if os.path.exists(f"{VAR}/lab.json"):
        os.remove(f"{VAR}/lab.json")


# =========================================================================== components
def bench_init(n):
    sys.path.insert(0, HERE)
    import bench
    bench.init_lab(n, os.path.join(HOME, "scenarios", f"lab{int(n):02d}.json"), force=True)
    chown_tree(os.path.join(HOME, "my-work", "bench"))


def disks(spec):
    for d in spec:
        run([sys.executable, os.path.join(HERE, "disklab.py"), "create", d["name"], str(d["mb"])], check=True)
    os.makedirs("/mnt/lab/data", exist_ok=True)
    os.makedirs("/mnt/lab/share", exist_ok=True)


PAYLOAD = """#!/bin/bash
# svc-update : pretends to be a system updater
while true; do
  echo "$(date -u +%FT%TZ) beacon -> 203.0.113.66:443 user=$USER" >> /tmp/.svc-beacon.log 2>/dev/null
  end=$((SECONDS+1)); while [ $SECONDS -lt $end ]; do :; done
  sleep 1
done
"""
DROPPER = """#!/bin/bash
# invoice.pdf.sh - a fake 'invoice' that installs the updater
echo "Opening invoice..."
mkdir -p ~/.local/share/.svc && cp /dev/null ~/.local/share/.svc/.installed
"""
MINER = """#!/bin/bash
# kcached : coin-miner lookalike
while true; do end=$((SECONDS+1)); while [ $SECONDS -lt $end ]; do :; done; sleep 0.5; done
"""


def malware(mode):
    os.makedirs(f"{VAR}/sec", exist_ok=True)
    run(["service", "cron", "start"])
    if mode == "full":
        useradd("efua")
        h = "/home/efua"
        write(f"{h}/Documents/lecture-notes-week9.txt", "Week 9: memory hierarchy...\n")
        write(f"{h}/Documents/budget-request.txt", "Request for 3 new projectors.\n")
        write(f"{h}/Downloads/invoice.pdf.sh", DROPPER, 0o755)
        write(f"{h}/.local/share/.svc/svc-update", PAYLOAD, 0o755)
        with open(f"{h}/.bashrc", "a") as fh:
            fh.write("\n(nohup ~/.local/share/.svc/svc-update >/dev/null 2>&1 &)\n")
        write(f"{h}/.config/autostart/system-update.desktop",
              "[Desktop Entry]\nType=Application\nName=System Update\nExec=/home/efua/.local/share/.svc/svc-update\nHidden=false\n")
        write(f"{h}/.config/webbrowser/prefs.json",
              json.dumps({"homepage": "http://best-search.example/?id=7781", "search_engine": "best-search",
                          "extensions": ["Coupon Helper", "PDF Viewer Pro"]}, indent=2) + "\n")
        run(["chown", "-R", "efua:efua", h])
        write("/etc/cron.d/efua-svc",
              "* * * * * efua pgrep -u efua -f svc-update >/dev/null || /home/efua/.local/share/.svc/svc-update >/dev/null 2>&1\n", 0o644)
        with open("/etc/hosts", "a") as fh:
            fh.write("203.0.113.66   mybank.example www.mybank.example\n")
        spawn(["/home/efua/.local/share/.svc/svc-update"], user="efua")
        sigs_old = {sha(f"{h}/Downloads/invoice.pdf.sh"): "Trojan.Dropper.FakeInvoice"}
        sigs_new = dict(sigs_old, **{sha(f"{h}/.local/share/.svc/svc-update"): "Backdoor.Beacon.SvcUpdate"})
        ticket = """# Job card: Efua's laptop

**From:** Dr Efua Owusu, Lecturer, Computer Science
**Reported:** this morning

"Since Monday my laptop has been very slow and the fan is always loud. When I open
my bank's website it looks a bit different and asked me to 'verify my card'. My
browser home page changed to some search site I've never heard of. On Friday I
opened an invoice someone emailed me, but it didn't show anything."

Follow the CompTIA malware removal procedure. Record what you find and do in
`my-work/answers/lab08.md`, and write the user-education note in
`my-work/lab08/user-education.md`.
"""
        write(os.path.join(HOME, "my-work", "lab08", "ticket.md"), ticket)
        chown_tree(os.path.join(HOME, "my-work", "lab08"))
    else:   # exam remnant
        write("/usr/local/lib/.kcache/kcached", MINER, 0o755)
        write("/etc/cron.d/sys-health", "* * * * * nobody pgrep -f kcached >/dev/null || /usr/local/lib/.kcache/kcached >/dev/null 2>&1\n", 0o644)
        spawn(["/usr/local/lib/.kcache/kcached"], user="nobody")
        sigs_old, sigs_new = {}, {sha("/usr/local/lib/.kcache/kcached"): "Trojan.CoinMiner.Kcached"}
    st = {"owner": "efua", "isolated": False, "restore": True,
          "points": [{"name": "Windows Update (last week)", "t": "2026-11-18T09:00:00Z"}],
          "defs": "2026.10.02", "defs_new": "2026.11.25", "sigs_old": sigs_old, "sigs_new": sigs_new}
    json.dump(st, open(f"{VAR}/sec/state.json", "w"), indent=1)
    open(f"{VAR}/sec/events.jsonl", "w").close()


def finance_monday(base):
    rnd = random.Random(7)
    write(f"{base}/budget/budget-2026.csv", "line,amount\nsalaries,410000\nutilities,38500\nIT,58000\n")
    write(f"{base}/payroll/payroll-2026-10.csv", "staff,net\nA001,6120\nA002,5480\nA003,7310\nA004,4990\n")
    write(f"{base}/reports/weekly-mon.txt", "Monday cash position: GHS 1,262,100\n")
    write(f"{base}/reports/draft-old.txt", "Old draft, to be deleted.\n")
    write(f"{base}/policies/expenses-policy.txt", "All claims need receipts within 30 days.\n")
    write(f"{base}/policies/handbook.txt", "".join(f"Section {i}: " + "".join(rnd.choice("abcdefgh ") for _ in range(70)) + "\n" for i in range(3000)))


def manifest(base):
    out = {}
    for root, dirs, files in os.walk(base):
        for f in files:
            p = os.path.join(root, f)
            out[os.path.relpath(p, os.path.dirname(base))] = sha(p)
    return out


def backup(mode):
    sys.path.insert(0, HERE)
    import pcday
    d = f"{VAR}/backup"
    os.makedirs(d, exist_ok=True)
    tmp = f"{d}/model/finance"
    shutil.rmtree(f"{d}/model", ignore_errors=True)
    finance_monday(tmp)
    pcday.change("Tuesday", tmp)
    pcday.change("Wednesday", tmp)
    json.dump(manifest(tmp), open(f"{d}/manifest-wed.json", "w"), indent=1)
    with open(f"{d}/manifest-wed.sha256", "w") as fh:
        for rel, h in sorted(manifest(tmp).items()):
            fh.write(f"{h}  {rel}\n")
    shutil.rmtree(f"{d}/model", ignore_errors=True)
    finance_monday("/srv/finance")
    os.makedirs("/backup", exist_ok=True)
    os.makedirs("/backup-offsite", exist_ok=True)
    if mode == "full":
        json.dump({"day": "Monday", "history": ["Monday"]}, open(f"{d}/day.json", "w"))
    else:   # exam: backups already exist, one file deleted by the user on Thursday
        snar = "/backup/finance.snar"
        for i, day in enumerate(["mon-full", "tue-inc", "wed-inc"], 1):
            if i > 1:
                pcday.change(["", "", "Tuesday", "Wednesday"][i], "/srv/finance")
            run(["tar", f"--listed-incremental={snar}", "-czf", f"/backup/finance-{i}-{day}.tar.gz",
                 "-C", "/srv", "finance"], check=True)
        os.remove("/srv/finance/payroll/payroll-2026-11.csv")
        json.dump({"day": "Thursday", "history": ["Thursday"]}, open(f"{d}/day.json", "w"))


def os_lab():
    useradd("intern")
    write("/opt/reports/report-gen", "#!/bin/bash\n# report-gen: stuck in a loop since the last update\nwhile :; do :; done\n", 0o755)
    spawn(["/opt/reports/report-gen"], user="intern")
    rnd = random.Random(42)
    lines = []
    errors = {"disk full on /data": 9, "database connection timed out": 17, "permission denied: /srv/accounts": 11}
    pool = [f"ERROR {m}" for m, k in errors.items() for _ in range(k)]
    pool += ["WARN high memory use"] * 25 + ["INFO user login ok"] * 300 + ["INFO backup finished"] * 38
    rnd.shuffle(pool)
    for i, msg in enumerate(pool):
        lines.append(f"2026-11-{10 + i // 40:02d} {8 + (i % 40) // 4:02d}:{(i * 7) % 60:02d}:00 app[{1000 + i}]: {msg}\n")
    write("/var/log/aplus/app.log", "".join(lines))
    os.makedirs(f"{VAR}/os", exist_ok=True)
    json.dump({"errors_total": sum(errors.values()), "disk_full": errors["disk full on /data"]},
              open(f"{VAR}/os/key.json", "w"))


def perm_fault():
    run(["groupadd", "-f", "hr"])
    useradd("kwesi", ["hr"])
    useradd("abena")
    if run(["id", "intern"]).returncode != 0:
        useradd("intern")
    write("/srv/shared/hr/salaries-2026.csv", "staff,salary\nA001,7200\nA002,6450\n")
    write("/srv/shared/hr/disciplinary/case-114.txt", "Confidential.\n")
    run(["chown", "-R", "root:hr", "/srv/shared/hr"])
    run(["chmod", "-R", "777", "/srv/shared/hr"])


# =========================================================================== main
def up(n):
    down()
    sc = scenario(n)
    os.makedirs(VAR, exist_ok=True)
    if sc.get("network"):
        r = subprocess.run([sys.executable, os.path.join(HERE, "netlab.py"), "up", str(n)])
        if r.returncode:
            raise SystemExit("labsetup: the virtual network did not start (run labctl doctor)")
    if sc.get("bench"):
        bench_init(n)
    if sc.get("disks"):
        disks(sc["disks"])
    if sc.get("malware"):
        malware(sc["malware"])
    if sc.get("backup"):
        backup(sc["backup"])
    if sc.get("os_lab"):
        os_lab()
    if sc.get("perm_fault"):
        perm_fault()
    json.dump({"lab": int(n)}, open(f"{VAR}/lab.json", "w"))
    print(f"Lab {int(n)} is ready: {sc['title']}")


def resume(n):
    sc = scenario(n)
    if sc.get("network"):
        subprocess.run([sys.executable, os.path.join(HERE, "netlab.py"), "resume", str(n)])
    if sc.get("disks"):
        subprocess.run([sys.executable, os.path.join(HERE, "disklab.py"), "attach"])
    run(["service", "cron", "start"])
    print(f"Lab {int(n)} resumed." + ("" if not sc.get("bench") else " (Your bench work is kept in my-work/bench.)"))


def main(argv):
    if os.geteuid() != 0:
        print("labsetup must run as root (labctl does this for you)")
        return 1
    if len(argv) >= 3 and argv[1] == "up":
        up(argv[2])
    elif len(argv) >= 3 and argv[1] == "resume":
        resume(argv[2])
    elif len(argv) >= 2 and argv[1] == "save":
        if len(argv) >= 3 and scenario(argv[2]).get("network"):
            subprocess.run([sys.executable, os.path.join(HERE, "netlab.py"), "save", argv[2]])
    elif len(argv) >= 2 and argv[1] == "down":
        down()
        print("Lab cleared.")
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
