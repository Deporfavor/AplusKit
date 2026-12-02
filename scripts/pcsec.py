#!/usr/bin/env python3
"""pcsec - the customer PC's security console (lab 8 and lab 10).

Analogy: the customer PC here is Linux, but CompTIA's malware procedure is written
for Windows. pcsec plays the Windows-only parts (System Restore, network isolation,
the anti-malware program), so you can follow all 7 steps in the right order while
you do the real investigation and clean-up with Linux tools.

  pcsec status                      summary of the customer PC's protection
  pcsec isolate on|off              unplug / reconnect the PC from the network (step 2)
  pcsec restore disable|enable      System Restore off (step 3) / back on (step 6)
  pcsec restore create "NAME"       make a restore point (step 6)
  pcsec update                      update the anti-malware definitions (step 4)
  pcsec scan                        full anti-malware scan (steps 4-5)
  pcsec quarantine PATH             move a malicious file into quarantine (step 4)
  pcsec schedule daily|weekly       schedule automatic scans (step 5)
"""
import datetime as dt
import hashlib
import json
import os
import shutil
import sys

ROOT = "/var/lib/aplus/sec"
STATE = os.path.join(ROOT, "state.json")
LOG = os.path.join(ROOT, "events.jsonl")
QUAR = os.path.join(ROOT, "quarantine")
SCAN_DIRS = ["/home/efua", "/opt", "/usr/local/lib", "/usr/local/bin", "/etc/cron.d", "/tmp"]


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def load():
    try:
        return json.load(open(STATE))
    except (OSError, ValueError):
        raise SystemExit("pcsec: there is no customer PC in this lab (labctl start-lab 8)")


def save(st):
    json.dump(st, open(STATE, "w"), indent=1)


def event(kind, **kw):
    with open(LOG, "a") as fh:
        fh.write(json.dumps({"t": now(), "event": kind, **kw}) + "\n")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(st):
    defs = st["defs"]
    sigs = st["sigs_new"] if defs == st["defs_new"] else st["sigs_old"]
    found = []
    for d in SCAN_DIRS:
        for root, dirs, files in os.walk(d):
            if root.startswith(ROOT):
                continue
            for f in files:
                p = os.path.join(root, f)
                try:
                    if os.path.islink(p) or os.path.getsize(p) > 5_000_000:
                        continue
                    h = sha(p)
                except OSError:
                    continue
                if h in sigs:
                    found.append((p, sigs[h]))
    if defs == st["defs_new"]:                       # newer engine also has heuristics
        for d in ("/etc/cron.d",):
            for f in os.listdir(d) if os.path.isdir(d) else []:
                p = os.path.join(d, f)
                txt = open(p, errors="ignore").read()
                if "/." in txt and ("svc-update" in txt or "kcached" in txt):
                    found.append((p, "Heuristic: scheduled task launches a hidden program (persistence)"))
    return found


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    if os.geteuid() != 0:
        os.execvp("sudo", ["sudo", "-E", sys.executable, os.path.realpath(__file__)] + argv[1:])
    st = load()
    cmd, args = argv[1], argv[2:]
    if cmd == "status":
        print(f"Customer PC: {st.get('owner', 'efua')}'s laptop")
        print(f"  Network ............. {'ISOLATED (unplugged, Wi-Fi off)' if st['isolated'] else 'connected'}")
        print(f"  System Restore ...... {'on' if st['restore'] else 'OFF'}   restore points: {len(st['points'])}")
        for p in st["points"]:
            print(f"      - {p['name']}  ({p['t'][:16]})")
        print(f"  Definitions ......... {st['defs']}" + ("  (out of date)" if st["defs"] != st["defs_new"] else "  (up to date)"))
        print(f"  Last scan ........... {st.get('last_scan', 'never')}")
        print(f"  Scheduled scans ..... {st.get('schedule') or 'none'}")
    elif cmd == "isolate" and args and args[0] in ("on", "off"):
        st["isolated"] = args[0] == "on"
        event("isolate", on=st["isolated"])
        print("Network cable unplugged and Wi-Fi switched off." if st["isolated"] else "Network reconnected.")
    elif cmd == "restore" and args:
        if args[0] == "disable":
            st["restore"] = False
            event("restore_disable")
            print("System Restore turned off: old restore points (which may hold the malware) are deleted.")
            st["points"] = []
        elif args[0] == "enable":
            st["restore"] = True
            event("restore_enable")
            print("System Restore turned on.")
        elif args[0] == "create":
            if not st["restore"]:
                print("pcsec: turn System Restore on first (pcsec restore enable)")
                return 1
            name = " ".join(args[1:]) or "Clean after malware removal"
            st["points"].append({"name": name, "t": now()})
            event("restore_point", name=name)
            print(f"Restore point created: {name}")
        else:
            print(__doc__)
            return 1
    elif cmd == "update":
        if st["isolated"]:
            print("Downloading definitions on the technician's USB stick (the PC itself stays offline)...")
        st["defs"] = st["defs_new"]
        event("update", defs=st["defs"])
        print(f"Definitions updated to {st['defs']}.")
    elif cmd == "scan":
        found = scan(st)
        st["last_scan"] = f"{now()[:16]}  {len(found)} threat(s)"
        event("scan", defs=st["defs"], threats=len(found), items=[f[0] for f in found])
        if not found:
            print("Scan complete: no threats found." + ("  (Definitions are out of date!)" if st["defs"] != st["defs_new"] else ""))
        for p, name in found:
            print(f"  THREAT  {name}\n          {p}")
        if found:
            print("\nQuarantine each file: sudo pcsec quarantine <path>   (and remove what starts it!)")
    elif cmd == "quarantine" and args:
        p = os.path.abspath(args[0])
        if not os.path.isfile(p):
            print(f"pcsec: no such file {p}")
            return 1
        os.makedirs(QUAR, exist_ok=True)
        dest = os.path.join(QUAR, p.strip("/").replace("/", "__"))
        shutil.move(p, dest)
        os.chmod(dest, 0o400)
        event("quarantine", path=p)
        print(f"Quarantined {p}. It can no longer run.")
    elif cmd == "schedule" and args and args[0] in ("daily", "weekly"):
        st["schedule"] = args[0]
        event("schedule", every=args[0])
        print(f"Full scan scheduled {args[0]}; definitions update automatically.")
    else:
        print(__doc__)
        return 1
    save(st)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
