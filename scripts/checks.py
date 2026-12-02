#!/usr/bin/env python3
"""checks - marks an A+ lab like an examiner with a clipboard: it reads the repair
bench job cards, looks at the real disks, users, files and processes, tests the
network, and writes an evidence file into my-work/evidence/.

  sudo checks.py N            (labctl check N runs this for you)
  CHECKS_MOCK=1 checks.py N   (developer test: nothing real is touched)
"""
import datetime as dt
import glob
import ipaddress
import json
import os
import re
import stat
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
HOME = os.environ.get("APLUS_HOME") or os.environ.get("CCNA_HOME") or os.path.dirname(HERE)
WORK = os.path.join(HOME, "my-work")
VAR = "/var/lib/aplus"
MOCK = os.environ.get("CHECKS_MOCK") == "1"


# ===================================================================== probes
def sh(cmd, ns=None, timeout=20):
    if MOCK:
        return 1, ""
    if ns:
        cmd = ["ip", "netns", "exec", ns] + cmd
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return 1, ""


def addrs(ns, iface="e0"):
    rc, out = sh(["ip", "-j", "-4", "addr", "show", "dev", iface], ns=ns)
    try:
        return [f"{a['local']}/{a['prefixlen']}" for i in json.loads(out or "[]") for a in i.get("addr_info", [])]
    except ValueError:
        return []


def default_gw(ns):
    rc, out = sh(["ip", "-j", "-4", "route", "show", "default"], ns=ns)
    try:
        d = json.loads(out or "[]")
        return d[0].get("gateway") if d else None
    except ValueError:
        return None


def resolv(ns):
    p = f"/etc/netns/{ns}/resolv.conf"
    return open(p).read() if os.path.exists(p) and not MOCK else ""


def curl(ns, url, needle):
    rc, out = sh(["curl", "-s", "-m", "5", url], ns=ns)
    return needle in out


def in_pool(ns, lo=100, hi=150, net="192.168.1.0/24"):
    for a in addrs(ns):
        ip = ipaddress.ip_interface(a).ip
        if ip in ipaddress.ip_network(net) and lo <= int(str(ip).split(".")[-1]) <= hi:
            return True
    return False


def leases():
    p = "/run/netlab/R1.leases"
    return open(p).read() if os.path.exists(p) and not MOCK else ""


def mac(ns):
    rc, out = sh(["cat", "/sys/class/net/e0/address"], ns=ns)
    return out.strip()


def exists(path):
    return not MOCK and os.path.exists(path)


def read(path):
    try:
        return open(path, errors="ignore").read() if not MOCK else ""
    except OSError:
        return ""


def user_exists(u):
    return sh(["id", u])[0] == 0


def group_members(g):
    rc, out = sh(["getent", "group", g])
    return set(out.strip().split(":")[-1].split(",")) if rc == 0 and out.strip() else set()


def as_user(u, cmd):
    return sh(["runuser", "-u", u, "--"] + cmd)[0] == 0


def running(name):
    """Is a lab program running? Matches its real command line only (not a shell that mentions it)."""
    rc, out = sh(["pgrep", "-f", rf"^(/usr)?/bin/(ba)?sh /\S*{name}$"])
    return rc == 0 and out.strip() != ""


def answers_written(n, min_extra=150):
    mine = os.path.join(WORK, "answers", f"lab{n:02d}.md")
    tmpl = os.path.join(HOME, "labs", "answers", f"lab{n:02d}.md")
    if not os.path.exists(mine):
        return False
    a, b = read(mine) if not MOCK else "", read(tmpl) if not MOCK else ""
    if MOCK:
        return False
    return a != b and len(a.strip()) - len(b.strip()) >= min_extra


def form_complete(path):
    """Markdown table form: every row's second cell must be filled."""
    txt = read(path)
    rows = [l for l in txt.splitlines() if l.startswith("|") and not l.startswith("|---") and "Field" not in l]
    if not rows:
        return False
    return all(len(l.strip("|").split("|")) >= 2 and l.strip("|").split("|")[1].strip() for l in rows)


# ===================================================================== bench helpers
def bench_state(n):
    if MOCK:
        return {"pcs": {}, "tickets": [], "spent": 0}
    try:
        return json.load(open(os.path.join(WORK, "bench", f"lab{n:02d}.json")))
    except (OSError, ValueError):
        return {"pcs": {}, "tickets": [], "spent": 0}


def ticket_ok(st, tid):
    import bench
    t = next((t for t in st["tickets"] if t["id"] == tid), None)
    if not t:
        return False, False, {}
    pc = st["pcs"][t["pc"]]
    fixed = all(bench.fault_fixed(pc, f) for f in t["faults"]) and bench.verified(pc, t.get("needs_stress", False))
    closed = t["status"] == "closed" and len(t.get("resolution", "")) >= 15
    return fixed, closed, t


def wasted(st):
    return [r for pc in st["pcs"].values() for r in pc.get("replaced", []) if not r.get("was_faulty")]


# ===================================================================== marker
class Marker:
    def __init__(self):
        self.items = []

    def add(self, desc, points, passed, hint="", got=None):
        got = points if (passed and got is None) else (got or 0)
        self.items.append((desc, points, min(got, points), hint))

    @property
    def score(self):
        return sum(g for _, _, g, _ in self.items), sum(p for _, p, _, _ in self.items)


def tickets_marks(m, st, spec):
    """spec: [(ticket id, points)] -> fixed+verified = points-1, closed = 1"""
    for tid, pts in spec:
        fixed, closed, t = ticket_ok(st, tid)
        title = t.get("title", tid)
        m.add(f"{tid} ({title}): fault fixed and verified", pts - 1, fixed,
              "After the fix, run bench power (and bench stress for heat or power problems)")
        m.add(f"{tid}: job card closed with a clear resolution", 1, closed, f'bench close {tid} "what was wrong, what you did"')


# ===================================================================== labs
def lab1(m):
    st = bench_state(1)
    fixed, closed, t = ticket_ok(st, "T1")
    steps = {k for k, v in t.get("steps", {}).items() if len(v.strip()) >= 10}
    m.add("All six troubleshooting steps recorded on the job card", 3, len(steps) == 6,
          'bench step 1 "..." through bench step 6 "..."', got={6: 3, 5: 2, 4: 2, 3: 1, 2: 1}.get(len(steps), 0))
    m.add("T1 fault fixed", 2, fixed)
    m.add("Fix verified by powering on afterwards", 1, fixed)
    m.add("T1 closed with a resolution", 1, closed)
    m.add("No good parts replaced or bought", 1, bool(t) and not wasted(st) and st.get("spent", 0) == 0,
          "The fix cost nothing: reseating is free")
    m.add("Questions answered", 2, answers_written(1))


def lab2(m):
    import bench
    st = bench_state(2)
    pc = st["pcs"].get("BUILD-1")
    rep = bench.build_report(pc) if pc and pc.get("bios") and not MOCK else {}
    pts = [2, 1, 2, 1, 1, 2]
    names = ["Windows 11 installed and booting (UEFI + Secure Boot + TPM)", "CPU with at least 8 cores",
             "At least 32 GB RAM, dual-channel, at rated speed",
             "Boots from an NVMe SSD of 1 TB or more, plus a 2 TB+ archive hard drive",
             "Dedicated graphics card, powered, with the monitor on it", "PSU load at most 80% and a passed stress test"]
    for n_, p in zip(names, pts):
        m.add(n_, p, rep.get(n_, False))
    m.add("Within the GHS 20,000 budget", 1, bool(pc) and 0 < st.get("spent", 0) <= 20000)


def lab3(m):
    st = bench_state(3)
    tickets_marks(m, st, [("T1", 2), ("T2", 2), ("T3", 3), ("T4", 2)])
    m.add("No good parts replaced (swap only what's proven faulty)", 1, bool(st["tickets"]) and not wasted(st))


def lab_disk(name):
    import disklab
    for img, dev in (disklab.attached().items() if not MOCK else []):
        if os.path.basename(img) == f"{name}.img":
            return dev
    return None


def blk(dev, key):
    rc, out = sh(["blkid", "-o", "value", "-s", key, dev])
    return out.strip()


def lab4(m):
    d1, d2 = lab_disk("disk1"), lab_disk("disk2")
    p1, p2 = (f"{d1}p1", f"{d1}p2") if d1 else ("", "")
    parts1 = len(glob.glob(f"/sys/block/{os.path.basename(d1)}/{os.path.basename(d1)}p*")) if d1 else 0
    m.add("disk1 has a GPT partition table with 2 partitions", 1, bool(d1) and blk(d1, "PTTYPE") == "gpt" and parts1 == 2)
    m.add("disk1 partition 1 is ext4, label DATA", 1, bool(d1) and blk(p1, "TYPE") == "ext4" and blk(p1, "LABEL") == "DATA")
    m.add("disk1 partition 2 is exFAT, label SHARE", 1, bool(d1) and blk(p2, "TYPE") == "exfat" and blk(p2, "LABEL") == "SHARE")
    mounted = any(l.split()[0] in (p1, f"/dev/lab/disk1p1") and l.split()[1] == "/mnt/lab/data"
                  for l in read("/proc/mounts").splitlines() if l) if d1 else False
    m.add("DATA is mounted on /mnt/lab/data and holds hello.txt", 1, mounted and exists("/mnt/lab/data/hello.txt"))
    q1 = f"{d2}p1" if d2 else ""
    m.add("disk2 uses MBR with one NTFS partition, label WINDATA", 1,
          bool(d2) and blk(d2, "PTTYPE") == "dos" and blk(q1, "TYPE") == "ntfs" and blk(q1, "LABEL") == "WINDATA")
    st = bench_state(4)
    import bench
    nas = st["pcs"].get("NAS-1")
    m.add("NAS-1: RAID 5 array md0 rebuilt (OPTIMAL)", 1, bool(nas) and bench.fault_fixed(nas, "raid_degraded:md0"))
    m.add("NAS-1: new RAID 1 array md1 of at least 4 TB", 1, bool(nas) and bench.fault_fixed(nas, "raid_new:md1/1/4000"))
    tickets_marks(m, st, [("R2", 2)])
    m.add("Questions answered", 1, answers_written(4))


def lab5(m):
    st = bench_state(5)
    for tid, pts in (("E1", 2), ("E2", 3), ("E3", 3)):
        fixed, closed, t = ticket_ok(st, tid)
        m.add(f"{tid} ({t.get('title', tid)}): fixed and verified", pts, fixed)
    allclosed = st["tickets"] and all(ticket_ok(st, t["id"])[1] for t in st["tickets"])
    m.add("All three job cards closed with resolutions", 1, bool(allclosed))
    m.add("No good parts replaced", 1, bool(st["tickets"]) and not wasted(st))


def lab6(m):
    lease_ok = in_pool("PC1") and mac("PC1") in leases() and mac("PC1")
    m.add("PC1 got a DHCP lease from the router's pool (.100-.150)", 2, lease_ok,
          "Is the DHCP service running? Does its pool match the LAN? Then: net PC1 dhcp")
    m.add("PC1 was given gateway 192.168.1.1 and DNS 192.168.1.1", 1,
          default_gw("PC1") == "192.168.1.1" and "nameserver 192.168.1.1" in resolv("PC1"))
    m.add("PC1 opens http://srv.isp.example", 1, curl("PC1", "http://srv.isp.example/", "You reached the Internet"))
    m.add("PC2 uses the right DNS server and opens the site by name", 2,
          "nameserver 192.168.1.1" in resolv("PC2") and curl("PC2", "http://srv.isp.example/", "You reached the Internet"))
    m.add("PC3 has the right default gateway and reaches the Internet", 2,
          default_gw("PC3") == "192.168.1.1" and curl("PC3", "http://203.0.113.10/", "You reached the Internet"))
    m.add("Ports table and questions answered", 2, answers_written(6, 300))


def lab7(m):
    m.add("Users amina and yaw exist", 1, user_exists("amina") and user_exists("yaw"))
    m.add("Group accounts contains amina and yaw", 1, {"amina", "yaw"} <= group_members("accounts"))
    ok = False
    if exists("/srv/accounts"):
        s = os.stat("/srv/accounts")
        import grp
        try:
            gname = grp.getgrgid(s.st_gid).gr_name
        except KeyError:
            gname = ""
        ok = s.st_uid == 0 and gname == "accounts" and stat.S_IMODE(s.st_mode) == 0o2770
    m.add("/srv/accounts is owned by root:accounts with mode 2770", 2, ok,
          "sudo chown root:accounts /srv/accounts ; sudo chmod 2770 /srv/accounts")
    m.add("amina can write there, intern cannot even look", 1,
          as_user("amina", ["touch", "/srv/accounts/.marker-test"]) and not as_user("intern", ["ls", "/srv/accounts"]))
    m.add("The runaway report-gen process has been stopped", 1, not MOCK and not running("report-gen"))
    m.add("The tree package is installed", 1, sh(["which", "tree"])[0] == 0)
    script = os.path.join(WORK, "lab07", "sysinfo.sh")
    rc, out = sh(["bash", script]) if exists(script) else (1, "")
    host = sh(["hostname"])[1].strip()
    good = (os.access(script, os.X_OK) if exists(script) else False) and \
        re.search(rf"^Hostname: {re.escape(host)}$", out, re.M) and \
        re.search(r"^IPv4: \d+\.\d+\.\d+\.\d+$", out, re.M) and re.search(r"^Disk free: \S+$", out, re.M)
    m.add("sysinfo.sh is executable and prints Hostname / IPv4 / Disk free", 2, bool(good),
          "chmod +x my-work/lab07/sysinfo.sh ; then run it: ./my-work/lab07/sysinfo.sh")
    m.add("Questions answered", 1, answers_written(7))


def sec_events():
    out = []
    for line in read(f"{VAR}/sec/events.jsonl").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def lab8(m):
    ev = sec_events()
    payload = "/home/efua/.local/share/.svc/svc-update"
    dropper = "/home/efua/Downloads/invoice.pdf.sh"
    m.add("The svc-update program is no longer running", 1, not MOCK and not running("svc-update"))
    cron = read("/etc/cron.d/efua-svc") + sh(["crontab", "-u", "efua", "-l"])[1]
    m.add("Its scheduled task (cron) is gone", 1, not MOCK and "svc-update" not in cron)
    m.add("Its other start-up entries (.bashrc, autostart) are gone", 1,
          not MOCK and "svc-update" not in read("/home/efua/.bashrc")
          and not exists("/home/efua/.config/autostart/system-update.desktop"))
    m.add("The hosts file no longer redirects mybank.example", 1, not MOCK and "mybank.example" not in read("/etc/hosts"))
    prefs = read("/home/efua/.config/webbrowser/prefs.json")
    m.add("The browser home page and search engine were reset", 1, bool(prefs) and "best-search" not in prefs)
    q = [e["path"] for e in ev if e["event"] == "quarantine"]
    m.add("Both malicious files are in quarantine (not just deleted)", 1, payload in q and dropper in q,
          "sudo pcsec quarantine <path>")
    tq = [e["t"] for e in ev if e["event"] == "quarantine"]
    last_q, first_q = (max(tq), min(tq)) if tq else ("", "")
    scans = [e for e in ev if e["event"] == "scan" and e["t"] > last_q]
    m.add("Definitions updated, then a final scan came back clean", 1,
          bool(tq) and any(e["event"] == "update" for e in ev) and bool(scans) and scans[-1]["threats"] == 0
          and scans[-1]["defs"] == "2026.11.25")
    iso = [e["t"] for e in ev if e["event"] == "isolate" and e.get("on")]
    dis = [e["t"] for e in ev if e["event"] == "restore_disable"]
    m.add("Order: isolated the PC and disabled System Restore BEFORE removing anything", 1,
          bool(tq) and bool(iso) and bool(dis) and min(iso) < first_q and min(dis) < first_q)
    after = [e["event"] for e in ev if e["t"] > last_q]
    m.add("After cleaning: scans scheduled, System Restore on, new restore point", 1,
          bool(tq) and any(e["event"] == "schedule" for e in ev) and "restore_enable" in after and "restore_point" in after)
    note = read(os.path.join(WORK, "lab08", "user-education.md"))
    items = [l for l in note.splitlines() if re.match(r"^\s*\d+\.\s+\S.{18,}", l)]
    m.add("User-education note with at least four real points", 1, len(items) >= 4)


def tar_list(path):
    rc, out = sh(["tar", "-tzf", path])
    return set(l.rstrip("/") for l in out.splitlines())


def lab9(m):
    archives = sorted(glob.glob("/backup/*.tar.gz")) if not MOCK else []
    lists = {a: tar_list(a) for a in archives}
    full = [a for a, l in lists.items() if "finance/policies/handbook.txt" in l]
    inc = [a for a, l in lists.items() if a not in full]
    m.add("A full (level 0) backup of /srv/finance exists in /backup", 1, bool(full))
    m.add("Tuesday incremental backup (only Tuesday's changes)", 1,
          any("finance/reports/weekly-tue.txt" in lists[a] and "finance/reports/weekly-wed.txt" not in lists[a] for a in inc))
    m.add("Wednesday incremental backup (only Wednesday's changes)", 1,
          any("finance/reports/weekly-wed.txt" in lists[a] and "finance/reports/weekly-tue.txt" not in lists[a] for a in inc))
    want = json.loads(read(f"{VAR}/backup/manifest-wed.json") or "{}")
    have = {}
    if os.path.isdir("/srv/finance") and not MOCK:
        import labsetup
        have = labsetup.manifest("/srv/finance")
    m.add("/srv/finance restored exactly to Wednesday evening (every file, no extras)", 3, bool(want) and have == want,
          "Restore the full backup, then each incremental in order, with --listed-incremental=/dev/null")
    import hashlib
    def h(p):
        return hashlib.sha256(open(p, "rb").read()).hexdigest()
    off = bool(archives) and all(exists(os.path.join("/backup-offsite", os.path.basename(a))) and
                                 h(a) == h(os.path.join("/backup-offsite", os.path.basename(a))) for a in archives)
    m.add("Every backup also copied off-site (/backup-offsite)", 1, off)
    m.add("Incident ticket complete", 2, form_complete(os.path.join(WORK, "lab09", "ticket.md")))
    m.add("Change request complete", 1, form_complete(os.path.join(WORK, "lab09", "change-request.md")))


def lab10(m):
    m.add("Network: PC1 gets a DHCP lease again and opens the web site", 2,
          in_pool("PC1") and mac("PC1") in leases() and curl("PC1", "http://srv.isp.example/", "You reached the Internet"),
          "Why is the DHCP server refusing? Read its log.")
    m.add("Malware: the miner is stopped and can't come back", 2,
          not MOCK and not running("kcached") and not exists("/etc/cron.d/sys-health")
          and not exists("/usr/local/lib/.kcache/kcached"))
    want = json.loads(read(f"{VAR}/backup/manifest-wed.json") or "{}").get("finance/payroll/payroll-2026-11.csv")
    f = "/srv/finance/payroll/payroll-2026-11.csv"
    import hashlib
    m.add("Backup: the deleted payroll file is restored, exactly", 2,
          bool(want) and exists(f) and hashlib.sha256(open(f, "rb").read()).hexdigest() == want)
    ok = False
    if exists("/srv/shared/hr"):
        import grp
        s = os.stat("/srv/shared/hr")
        try:
            gname = grp.getgrgid(s.st_gid).gr_name
        except KeyError:
            gname = ""
        world = any(stat.S_IMODE(os.stat(os.path.join(r, x)).st_mode) & 0o007
                    for r, ds, fs in os.walk("/srv/shared/hr") for x in ds + fs)
        ok = gname == "hr" and stat.S_IMODE(s.st_mode) in (0o770, 0o2770) and not world
    m.add("Permissions: HR folder is group hr only, nothing readable by others", 2, ok)
    m.add("Access: abena can read the HR files, intern cannot", 2,
          "abena" in group_members("hr") and as_user("abena", ["cat", "/srv/shared/hr/salaries-2026.csv"])
          and not as_user("intern", ["cat", "/srv/shared/hr/salaries-2026.csv"]))


LABS = {1: lab1, 2: lab2, 3: lab3, 4: lab4, 5: lab5, 6: lab6, 7: lab7, 8: lab8, 9: lab9, 10: lab10}


# ===================================================================== evidence
def state_dump(n):
    parts = []
    st = bench_state(n)
    if st.get("tickets"):
        parts.append("### Repair bench job cards")
        for t in st["tickets"]:
            parts.append(f"{t['id']} [{t['status']}] {t['title']}\n  steps: {json.dumps(t.get('steps', {}))}\n"
                         f"  resolution: {t.get('resolution', '')}")
        parts.append(f"Spent: GHS {st.get('spent', 0)}  Purchases: {json.dumps(st.get('purchases', []))}")
        parts.append("Bench log (last 60 commands):\n" + "\n".join(f"  {e['t']} {e['pc']}: {e['cmd']} -> {e['result']}"
                                                              for e in st.get("log", [])[-60:]))
    ev = sec_events()
    if ev:
        parts.append("### Security console events\n" + "\n".join(json.dumps(e) for e in ev))
    if os.path.exists("/run/netlab/state.json"):
        for nsn in json.load(open("/run/netlab/state.json")).get("nodes", {}):
            if nsn.startswith("PC"):
                parts.append(f"### {nsn}: {' '.join(addrs(nsn))} gw {default_gw(nsn)} | {resolv(nsn).strip()}")
    return "\n".join(parts)


def main(argv):
    if len(argv) < 2 or not argv[1].isdigit() or int(argv[1]) not in LABS:
        print(__doc__)
        return 2
    n = int(argv[1])
    m = Marker()
    print(f"Marking lab {n}...")
    LABS[n](m)
    got, total = m.score
    user = os.environ.get("USER_NAME") or os.environ.get("GITHUB_USER") or "student"
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = []
    for desc, pts, g, hint in m.items:
        lines.append(f"[{'PASS' if g == pts else ('PART' if g else 'FAIL')} {g}/{pts}] {desc}")
        col = "\033[32m✔" if g == pts else ("\033[33m~" if g else "\033[31m✘")
        print(f"  {col}\033[0m {desc}  ({g}/{pts})")
        if g < pts and hint:
            print(f"      hint: {hint}")
    print(f"\n  SCORE: {got}/{total}")
    os.makedirs(os.path.join(WORK, "evidence"), exist_ok=True)
    path = os.path.join(WORK, "evidence", f"lab{n:02d}_{user}.txt")
    with open(path, "w") as fh:
        fh.write(f"A+ Lab Kit evidence\nLab: {n:02d}\nStudent: {user}\n"
                 f"Codespace: {os.environ.get('CODESPACE_NAME', 'local')}\nGenerated: {stamp}\n"
                 f"SCORE: {got}/{total}\n\n--- checks ---\n" + "\n".join(lines) +
                 "\n\n--- state ---\n" + state_dump(n) + "\n")
    print(f"  Evidence written to my-work/evidence/{os.path.basename(path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
