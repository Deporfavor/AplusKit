#!/usr/bin/env python3
"""bench - the virtual repair bench.

Analogy: a flight simulator for PC technicians. Nothing here is a real PC, but
every PC behaves by the same rules as a real one: no power without a live outlet,
a switched-on PSU and a connected 24-pin; no POST without a seated CPU and good
RAM; overheating when the cooler is clogged. You find faults the way a technician
does (look, test, swap one thing at a time) and every action is logged.

  bench                          overview: tickets + the PC on your bench
  bench tickets | ticket T1      the job cards
  bench pc PC-2                  put another PC on the bench
  bench inspect [part]           look inside (stickers, cables, dust...)
  bench power                    press the power button and watch/listen
  bench stress                   10-minute CPU+GPU load test (heat and power)
  bench info                     system information (like Windows "About")
  bench test outlet|psu|cmos|ram|disk [port]|temps|monitor
  bench connect|disconnect atx24|eps8|front-panel|cpu-fan|gpu-power|display-gpu|display-board|power-cable|monitor
  bench switch psu on|off
  bench reseat ram:A2|gpu|cpu|cooler|storage:SATA1
  bench clean                    blow the dust out (compressed air)
  bench repaste                  clean old thermal paste, apply new
  bench replace <part:slot> <PART-ID>     e.g. bench replace ram:B2 RAM-D4-8-3200
  bench add <PART-ID> [slot]     build / upgrade: bench add RAM-D5-16-5600 A2
  bench remove <part:slot>
  bench bios | bench bios set <key> <value> | bench bios defaults
  bench clone <from-port> <to-port>        copy OS + user data to another drive
  bench install-os <port>        install Windows 11 on a drive
  bench raid status | create <md1> <level> <ports...> | rebuild <md0> | delete <md1>
  bench parts [category]         parts catalogue with prices (GHS)
  bench manual                   motherboard manual (slots, beep codes)
  bench step <1-6> "text"        record a troubleshooting-methodology step
  bench note "text"              any other note for the job card
  bench close T1 "resolution"    close the ticket (after you have verified the fix)
  bench cost                     what you have spent
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
HOME = os.environ.get("APLUS_HOME") or os.environ.get("CCNA_HOME") or os.path.dirname(HERE)
PARTS = json.load(open(os.path.join(HERE, "parts.json")))
PARTS.pop("_note", None)
CUR = os.path.expanduser("~/.aplus/current-lab")
STEP_NAMES = {
    1: "Identify the problem",
    2: "Establish a theory of probable cause",
    3: "Test the theory to determine the cause",
    4: "Establish a plan of action and implement the solution",
    5: "Verify full system functionality and implement preventive measures",
    6: "Document findings, actions and outcomes",
}
TTY = sys.stdout.isatty()


def c(text, code):
    return f"\033[{code}m{text}\033[0m" if TTY else text


def ok(t):   print(c("  ✔ ", "32") + t)
def bad(t):  print(c("  ✘ ", "31") + t)
def say(t):  print("  " + t)
def head(t): print(c(t, "1"))


class BenchError(Exception):
    pass


def P(part_id):
    if part_id not in PARTS:
        raise BenchError(f"unknown part '{part_id}'. See: bench parts")
    return PARTS[part_id]


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# =========================================================================== state
def lab_number():
    try:
        return int(open(CUR).read().strip())
    except (OSError, ValueError):
        return None


def state_path(lab):
    return os.path.join(HOME, "my-work", "bench", f"lab{int(lab):02d}.json")


def load(lab=None):
    lab = lab or lab_number()
    if not lab or not os.path.exists(state_path(lab)):
        raise BenchError("there is no repair bench in the current lab. Start one with: labctl start-lab N")
    return json.load(open(state_path(lab))), lab


def save(st, lab):
    os.makedirs(os.path.dirname(state_path(lab)), exist_ok=True)
    tmp = state_path(lab) + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(st, fh, indent=1)
    os.replace(tmp, state_path(lab))


def log(st, cmd, result=""):
    st.setdefault("log", []).append({"t": now(), "pc": st.get("current"), "cmd": cmd, "result": result})


def pc_of(st, name=None):
    return st["pcs"][name or st["current"]]


def changed(pc, what):
    pc.setdefault("flags", {})["changed_at"] = now()
    pc["flags"]["last_change"] = what


# =========================================================================== derived facts
def ram_sticks(pc):
    return {s: r for s, r in pc.get("ram", {}).items()}


def ram_total(pc):
    return sum(P(r["part"])["gb"] for r in pc.get("ram", {}).values())


def channel_mode(pc):
    slots = set(pc.get("ram", {}))
    if not slots:
        return "none"
    a = any(s.startswith("A") for s in slots)
    b = any(s.startswith("B") for s in slots)
    return "dual-channel" if a and b else "single-channel"


def ram_speed(pc):
    sticks = [P(r["part"]) for r in pc.get("ram", {}).values()]
    if not sticks:
        return 0
    rated = min(s["speed"] for s in sticks)
    return rated if pc["bios"].get("xmp") else min(s["base"] for s in sticks)


def power_draw(pc):
    w = 50                                        # board, fans, USB
    if pc.get("cpu"):
        w += P(pc["cpu"]["part"])["watts"]
    if pc.get("gpu"):
        w += P(pc["gpu"]["part"])["watts"]
    w += 5 * len(pc.get("ram", {}))
    w += sum(8 if P(d["part"])["kind"] == "HDD" else 4 for d in pc.get("storage", {}).values())
    return w


def cpu_temp(pc, load=True):
    if not pc.get("cpu"):
        return None
    heat = P(pc["cpu"]["part"])["watts"] if load else 20
    cool = pc.get("cooler")
    if not cool or not cool.get("seated", True):
        cap = 8
    else:
        cap = P(cool["part"])["capacity"]
        if pc["cpu"]["part"] in PARTS and P(pc["cpu"]["part"])["socket"] not in P(cool["part"])["sockets"]:
            cap = 8
        if not cool.get("fan", True):
            cap = 15
        cap *= {0: 1.0, 1: 0.8, 2: 0.6, 3: 0.4}[pc.get("case", {}).get("dust", 0)]
        cap *= {"good": 1.0, "dry": 0.55, "none": 0.3}[cool.get("paste", "good")]
    return round(30 + 55 * heat / max(cap, 1))


def boot_device(pc):
    for port in pc["bios"].get("boot_order", []):
        d = pc.get("storage", {}).get(port)
        if d and d.get("health") != "dead" and d.get("os"):
            return port
    return None


def has_display_path(pc):
    """-> (signal_ok, reason)"""
    disp = pc.get("display", {})
    if disp.get("monitor", "on") != "on":
        return False, "monitor switched off"
    cable = disp.get("cable")
    if cable is None:
        return False, "no display cable"
    if pc.get("gpu"):
        if cable == "board":
            return False, "cable in the motherboard port, but a graphics card is installed (onboard video is disabled)"
        return True, ""
    if cable == "gpu":
        return False, "cable plugged into an empty slot cover"
    if not P(pc["cpu"]["part"]).get("igpu"):
        return False, "this CPU has no integrated graphics"
    return True, ""


# =========================================================================== power-on simulation
def simulate_power(pc):
    """-> (code, list_of_observations)"""
    obs = []
    if pc.get("outlet", "live") != "live":
        return "NO_POWER", ["Nothing at all: no fans, no lights, no sound."]
    if not pc.get("power_cable", True):
        return "NO_POWER", ["Nothing at all: no fans, no lights, no sound."]
    psu = pc.get("psu")
    if not psu:
        return "NO_POWER", ["There is no power supply in this case."]
    if psu.get("switch", "on") != "on":
        return "NO_POWER", ["Nothing at all: no fans, no lights, no sound."]
    if psu.get("health") == "dead":
        return "NO_POWER", ["Nothing at all. (You may have heard a faint click from the back of the PC.)"]
    board = pc.get("board")
    if not board:
        return "NO_POWER", ["The PSU fan doesn't move. There's no motherboard to switch it on."]
    obs.append("A small green standby LED on the motherboard is lit.")
    if not pc.get("front_panel", True):
        return "NO_POWER", obs + ["You press the power button... nothing happens."]
    if not board.get("atx24", True):
        return "NO_POWER", obs + ["The fans twitch for a split second, then nothing."]
    obs.append("Fans spin up.")
    if not board.get("eps8", True):
        return "NO_POST", obs + ["No beeps, no picture. The CPU debug LED on the motherboard stays lit."]
    cpu = pc.get("cpu")
    if not cpu or not cpu.get("seated", True):
        return "NO_POST", obs + ["No beeps, no picture. The CPU debug LED on the motherboard stays lit."]
    sticks = ram_sticks(pc)
    if not sticks or any(not r.get("seated", True) or r.get("health") == "dead" for r in sticks.values()):
        return "BEEP_RAM", obs + ["Long beeps that repeat over and over. The DRAM debug LED stays lit. Nothing on screen."]
    gpu = pc.get("gpu")
    if gpu and (not gpu.get("seated", True) or (P(gpu["part"])["pcie8"] > 0 and not gpu.get("power", True))):
        return "BEEP_VIDEO", obs + ["One long beep and three short beeps. The VGA debug LED stays lit. Nothing on screen."]
    if not gpu and not P(cpu["part"]).get("igpu"):
        return "BEEP_VIDEO", obs + ["One long beep and three short beeps. The VGA debug LED stays lit. Nothing on screen."]
    obs.append("One short beep: POST passed.")
    signal, why = has_display_path(pc)
    msgs = []
    if board.get("cmos_v", 3.0) < 2.5:
        pc["bios"] = dict(pc.get("bios_defaults", pc["bios"]))
        msgs.append("Screen: 'CMOS checksum error - defaults loaded'. The BIOS clock says 1 Jan 2009, 00:00.")
    cool = pc.get("cooler")
    if cool and not cool.get("fan", True):
        msgs.append("Screen: 'CPU Fan Error! Press F1 to continue'.")
    dev = boot_device(pc)
    if dev is None:
        msgs.append("Screen: 'Reboot and select proper boot device or insert boot media'.")
        code = "NO_BOOT"
    else:
        d = pc["storage"][dev]
        if d.get("health") == "failing":
            msgs.append(f"Windows takes over 4 minutes to start from {dev}. You hear a rhythmic clicking from the drive.")
            code = "BOOT_SLOW"
        else:
            msgs.append(f"Windows starts normally from {dev}.")
            code = "BOOT_OK"
    if not signal:
        obs.append(f"The monitor says 'No signal'. ({'You hear the Windows start-up sound.' if code.startswith('BOOT') else ''})")
        return "NO_SIGNAL", obs
    return code, obs + msgs


def simulate_stress(pc):
    code, obs = simulate_power(pc)
    if not code.startswith("BOOT"):
        return "NOT_BOOTED", ["The PC has to boot into Windows first. Run: bench power"]
    t = cpu_temp(pc)
    draw = power_draw(pc)
    psu_w = P(pc["psu"]["part"])["watts"]
    lines = [f"Running a 10-minute CPU + GPU stress test. Estimated draw: {draw} W on a {psu_w} W PSU "
             f"({round(100 * draw / psu_w)}% load)."]
    if draw > psu_w:
        return "POWER_SHUTDOWN", lines + ["After 20 seconds the PC switches off instantly, with no warning: the PSU's overload protection tripped."]
    if t >= 100:
        return "THERMAL_SHUTDOWN", lines + [f"CPU temperature climbs: 70... 85... 98... {t} °C. After about 3 minutes the PC switches itself off to protect the CPU."]
    if any(r.get("health") == "flaky" for r in pc.get("ram", {}).values()):
        return "BSOD", lines + ["After 6 minutes: blue screen, stop code MEMORY_MANAGEMENT."]
    if t >= 90:
        return "THROTTLE", lines + [f"CPU reaches {t} °C and the clock speed drops (thermal throttling). Slow, but it survives."]
    if draw > 0.9 * psu_w:
        return "STRESS_WARN", lines + [f"Passed, CPU peak {t} °C, but the PSU is running at over 90% load: expect it to age fast."]
    return "STRESS_OK", lines + [f"Passed. CPU peak {t} °C. Power and cooling are fine."]


# =========================================================================== tests
def smart(d):
    hours = d.get("hours", 8000)
    if d.get("health") == "dead":
        return None
    if d.get("health") == "failing":
        return {"Overall health": "PASSED (but see attributes)", "Reallocated_Sector_Ct": 412,
                "Current_Pending_Sector": 37, "Offline_Uncorrectable": 12, "Power_On_Hours": hours,
                "Temperature_Celsius": 44, "Verdict": "Drive is failing: back up now and replace"}
    return {"Overall health": "PASSED", "Reallocated_Sector_Ct": 0, "Current_Pending_Sector": 0,
            "Offline_Uncorrectable": 0, "Power_On_Hours": hours, "Temperature_Celsius": 34, "Verdict": "Healthy"}


def do_test(st, pc, what, arg=None):
    if what == "outlet":
        v = "230 V AC" if pc.get("outlet", "live") == "live" else "0 V"
        say(f"Socket tester on the wall outlet: {v}")
        return v
    if what == "psu":
        psu = pc.get("psu")
        if not psu:
            raise BenchError("no PSU installed")
        if psu.get("switch") != "on" or pc.get("outlet") != "live" or not pc.get("power_cable", True):
            say("PSU tester: all rails 0.00 V (is it plugged in and switched on?)")
            return "off"
        if psu.get("health") == "dead":
            rails = {"+12V": "0.00", "+5V": "0.00", "+3.3V": "0.00", "-12V": "0.00", "+5VSB": "4.98"}
        else:
            rails = {"+12V": "12.06", "+5V": "5.02", "+3.3V": "3.31", "-12V": "-11.94", "+5VSB": "5.01"}
        say("PSU tester (24-pin plugged into the tester):")
        for k, v in rails.items():
            say(f"   {k:<6} {v} V")
        say("   PG (power good): " + ("FAIL" if psu.get("health") == "dead" else "OK, 270 ms"))
        return psu.get("health")
    if what == "cmos":
        v = pc["board"].get("cmos_v", 3.0)
        say(f"Multimeter on the CR2032 coin cell: {v:.2f} V  (a new cell reads about 3.0 V; below 2.5 V settings get lost)")
        return v
    if what == "ram":
        code, _ = simulate_power(pc)
        if code in ("NO_POWER", "NO_POST", "BEEP_RAM"):
            raise BenchError("memtest needs a PC that passes POST. Find out why it won't POST first.")
        say("Memory diagnostic (4 passes):")
        for s, r in sorted(pc["ram"].items()):
            res = "errors at 0x1F3A2C40, 0x1F3A2C48 ... FAIL" if r.get("health") == "flaky" else "no errors"
            say(f"   Slot {s}  {P(r['part'])['name']:<22} {res}")
        return "done"
    if what == "disk":
        ports = [arg] if arg else sorted(pc.get("storage", {}))
        for port in ports:
            d = pc.get("storage", {}).get(port)
            if not d:
                raise BenchError(f"no drive in {port}")
            s = smart(d)
            say(f"SMART report for {port}  ({P(d['part'])['name']})")
            if s is None:
                say("   Drive not detected: no response on the bus. It does not spin up.")
                continue
            for k, v in s.items():
                say(f"   {k:<24} {v}")
        return "done"
    if what == "temps":
        code, _ = simulate_power(pc)
        if not code.startswith("BOOT") and code != "NO_SIGNAL":
            raise BenchError("the PC must be running to read temperatures")
        say(f"Hardware monitor at idle: CPU {cpu_temp(pc, load=False)} °C. Under load it would reach about {cpu_temp(pc)} °C.")
        say(f"CPU fan: {'1150 RPM' if pc.get('cooler', {}).get('fan', True) else '0 RPM'}")
        return "done"
    if what == "monitor":
        on = pc.get("display", {}).get("monitor", "on") == "on"
        say("You plug the monitor into a known-good laptop: " + ("picture OK. The monitor works." if on else
            "still black, and its power LED is off. Is it switched on?"))
        return "done"
    raise BenchError("test what? outlet | psu | cmos | ram | disk [port] | temps | monitor")


# =========================================================================== inspect / status
def describe(pc):
    board = pc.get("board")
    print(c(f"\n  {pc['name']}", "1") + f"   {pc.get('desc', '')}")
    say(f"Wall outlet ............ {pc.get('outlet', 'live')}   power cable: {'plugged in' if pc.get('power_cable', True) else 'UNPLUGGED'}")
    if pc.get("psu"):
        say(f"PSU .................... {P(pc['psu']['part'])['name']}   switch: {pc['psu'].get('switch', 'on')}")
    if pc.get("case"):
        dust = ["clean", "light dust", "dusty", "thick dust, clogged fans and heatsink"][pc["case"].get("dust", 0)]
        say(f"Case ................... {P(pc['case']['part'])['name']}   ({dust})")
    if not board:
        say("Motherboard ............ (none)")
        return
    say(f"Motherboard ............ {P(board['part'])['name']}")
    say(f"   24-pin: {'connected' if board.get('atx24', True) else 'NOT CONNECTED'}   "
        f"8-pin CPU: {'connected' if board.get('eps8', True) else 'NOT CONNECTED'}   "
        f"front panel: {'connected' if pc.get('front_panel', True) else 'NOT CONNECTED'}")
    cpu = pc.get("cpu")
    say(f"CPU .................... {P(cpu['part'])['name'] if cpu else '(empty socket)'}")
    cool = pc.get("cooler")
    if cool:
        paste = {"good": "fresh paste", "dry": "paste dry and cracked", "none": "NO paste"}[cool.get("paste", "good")]
        say(f"Cooler ................. {P(cool['part'])['name']}   fan cable: "
            f"{'connected' if cool.get('fan', True) else 'NOT CONNECTED'}   ({paste})")
    slots = P(board["part"])["slots"]
    for s in slots:
        r = pc.get("ram", {}).get(s)
        if r:
            seat = "" if r.get("seated", True) else c("  <- not fully clicked in, one end is raised", "33")
            say(f"RAM slot {s:<14} {P(r['part'])['name']}{seat}")
        else:
            say(f"RAM slot {s:<14} (empty)")
    for port in P(board["part"])["m2"] + P(board["part"])["sata"]:
        d = pc.get("storage", {}).get(port)
        if d:
            tags = ", ".join(t for t, on in (("Windows", d.get("os")), ("user files", d.get("userdata"))) if on)
            say(f"{port:<22} {P(d['part'])['name']}" + (f"   [{tags}]" if tags else ""))
    gpu = pc.get("gpu")
    if gpu:
        pw = "" if P(gpu["part"])["pcie8"] == 0 else f"   PCIe power: {'connected' if gpu.get('power', True) else 'NOT CONNECTED'}"
        seat = "" if gpu.get("seated", True) else "   (not fully seated)"
        say(f"Graphics card .......... {P(gpu['part'])['name']}{pw}{seat}")
    disp = pc.get("display", {})
    where = {"gpu": "graphics card HDMI port", "board": "motherboard HDMI port", None: "not connected"}[disp.get("cable")]
    say(f"Monitor cable .......... {where}   monitor: {disp.get('monitor', 'on')}")
    if pc.get("raid"):
        for md, a in pc["raid"].items():
            say(f"RAID {md} ............... RAID {a['level']} on {', '.join(a['members'])}")


def overview(st):
    pc = pc_of(st)
    head(f"\nRepair bench  ·  lab {st.get('lab')}  ·  spent GHS {st.get('spent', 0):,}" +
         (f" of GHS {st['budget']:,} budget" if st.get("budget") else ""))
    for t in st.get("tickets", []):
        mark = c("CLOSED", "32") if t["status"] == "closed" else c("OPEN", "33")
        on = "  <- on your bench" if t["pc"] == st["current"] else ""
        say(f"[{t['id']}] {mark}  {t['pc']}: {t['title']}{on}")
    describe(pc)
    print("\n  Next: bench ticket <id>  |  bench power  |  bench inspect  |  bench help")


def show_ticket(t):
    head(f"\nJob card {t['id']}  ·  {t['pc']}  ·  {t['status'].upper()}")
    say(f"From:     {t.get('from', '')}")
    say(f"Problem:  {t['title']}")
    for line in t.get("symptom", "").split("\n"):
        say(f"          {line}")
    if t.get("requirements"):
        say("Requirements:")
        for r in t["requirements"]:
            say(f"   - {r}")
    steps = t.get("steps", {})
    if steps:
        say("Methodology steps recorded:")
        for n in sorted(steps, key=int):
            say(f"   {n}. {STEP_NAMES[int(n)]}: {steps[n]}")
    if t.get("resolution"):
        say(f"Resolution: {t['resolution']}")


# =========================================================================== actions
def parse_target(tok):
    if ":" in tok:
        a, b = tok.split(":", 1)
        return a.lower(), b.upper()
    return tok.lower(), None


def need_board(pc):
    if not pc.get("board"):
        raise BenchError("install a motherboard first")
    return P(pc["board"]["part"])


def charge(st, pc, part_id, why):
    price = P(part_id)["price"]
    st["spent"] = st.get("spent", 0) + price
    st.setdefault("purchases", []).append({"t": now(), "pc": pc["name"], "part": part_id, "price": price, "for": why})
    return price


def record_replacement(pc, comp, old, was_faulty):
    pc.setdefault("replaced", []).append({"comp": comp, "old": old, "was_faulty": was_faulty, "t": now()})


def do_connect(pc, what, on):
    b = pc.get("board")
    w = what.lower()
    if w == "power-cable":
        pc["power_cable"] = on
    elif w == "monitor":
        pc.setdefault("display", {})["monitor"] = "on" if on else "off"
    elif w in ("display-gpu", "display-board"):
        if on:
            if w == "display-gpu" and not pc.get("gpu"):
                raise BenchError("there is no graphics card to plug the cable into")
            pc.setdefault("display", {})["cable"] = w.split("-")[1]
        else:
            pc.setdefault("display", {})["cable"] = None
    elif w in ("atx24", "eps8"):
        if not b:
            raise BenchError("no motherboard")
        if not pc.get("psu"):
            raise BenchError("no PSU to connect")
        b[w] = on
    elif w == "front-panel":
        if not b:
            raise BenchError("no motherboard")
        pc["front_panel"] = on
    elif w == "cpu-fan":
        if not pc.get("cooler"):
            raise BenchError("no cooler installed")
        pc["cooler"]["fan"] = on
    elif w == "gpu-power":
        g = pc.get("gpu")
        if not g:
            raise BenchError("no graphics card installed")
        need = P(g["part"])["pcie8"]
        if need == 0:
            raise BenchError("this card is powered by the slot alone: it has no PCIe power socket")
        have = P(pc["psu"]["part"])["pcie8"] if pc.get("psu") else 0
        if on and need > have:
            raise BenchError(f"the card needs {need} PCIe 8-pin cables but this PSU only has {have}")
        g["power"] = on
    else:
        raise BenchError("connect what? atx24 | eps8 | front-panel | cpu-fan | gpu-power | display-gpu | display-board | power-cable | monitor")
    changed(pc, f"{'connect' if on else 'disconnect'} {w}")


def do_reseat(pc, target):
    comp, slot = parse_target(target)
    if comp == "ram":
        sticks = pc.get("ram", {})
        for s in ([slot] if slot else list(sticks)):
            if s not in sticks:
                raise BenchError(f"no RAM in slot {s}")
            sticks[s]["seated"] = True
        say(f"Reseated RAM {'in ' + slot if slot else 'in every slot'}: clips clicked shut at both ends.")
    elif comp in ("gpu", "cpu", "cooler"):
        if not pc.get(comp):
            raise BenchError(f"no {comp} installed")
        pc[comp]["seated"] = True
        if comp == "cooler" and pc["cooler"].get("paste") == "none":
            say("Careful: there's no thermal paste on the CPU.")
        say(f"Reseated the {comp}.")
    elif comp == "storage":
        if slot not in pc.get("storage", {}):
            raise BenchError(f"no drive in {slot}")
        say(f"Reseated the drive in {slot}. (A failing drive stays failing.)")
    else:
        raise BenchError("reseat what? ram[:SLOT] | gpu | cpu | cooler | storage:PORT")
    changed(pc, f"reseat {target}")


def install(pc, part_id, slot=None, st=None, why="install"):
    p = P(part_id)
    cat = p["cat"]
    if cat == "case":
        if pc.get("case"):
            raise BenchError("there is already a case")
        pc["case"] = {"part": part_id, "dust": 0}
    elif cat == "motherboard":
        if not pc.get("case"):
            raise BenchError("put the motherboard in a case: add a case first")
        if p["form"] not in P(pc["case"]["part"])["fits"]:
            raise BenchError(f"a {p['form']} board does not fit in this case (it fits {', '.join(P(pc['case']['part'])['fits'])})")
        if pc.get("board"):
            raise BenchError("there is already a motherboard: use replace")
        pc["board"] = {"part": part_id, "atx24": False, "eps8": False, "cmos_v": 3.0}
        pc["front_panel"] = False
    elif cat == "cpu":
        b = need_board(pc)
        if pc.get("cpu"):
            raise BenchError("the socket already has a CPU: use replace")
        if p["socket"] != b["socket"]:
            raise BenchError(f"the CPU will not go in: it is {p['socket']} and the board's socket is {b['socket']}")
        pc["cpu"] = {"part": part_id, "seated": True}
    elif cat == "cooler":
        if not pc.get("cpu"):
            raise BenchError("install the CPU before the cooler")
        if P(pc["cpu"]["part"])["socket"] not in p["sockets"]:
            raise BenchError(f"this cooler has no mounting bracket for {P(pc['cpu']['part'])['socket']}")
        if pc.get("cooler"):
            raise BenchError("there is already a cooler: use replace")
        pc["cooler"] = {"part": part_id, "seated": True, "fan": False, "paste": "good"}
        say("Pre-applied thermal paste is on the cooler base. Remember: bench connect cpu-fan")
    elif cat == "ram":
        b = need_board(pc)
        slot = (slot or "").upper()
        if slot not in b["slots"]:
            raise BenchError(f"which slot? This board has {', '.join(b['slots'])}. (Read: bench manual)")
        if slot in pc.setdefault("ram", {}):
            raise BenchError(f"slot {slot} is taken: use replace")
        if p["type"] != b["ram"]:
            raise BenchError(f"the notch doesn't line up: this is {p['type']} and the board takes {b['ram']}")
        pc["ram"][slot] = {"part": part_id, "seated": True, "health": "good"}
    elif cat == "storage":
        b = need_board(pc)
        slot = (slot or "").upper()
        if p["form"] == "M.2" and slot not in b["m2"]:
            raise BenchError(f"an M.2 drive goes in an M.2 slot: {', '.join(b['m2'])}")
        if p["form"] != "M.2" and slot not in b["sata"]:
            raise BenchError(f"a SATA drive needs a SATA port: {', '.join(b['sata'])}")
        if slot in pc.setdefault("storage", {}):
            raise BenchError(f"{slot} is taken")
        pc["storage"][slot] = {"part": part_id, "health": "good", "os": False, "userdata": False}
        if p["bus"] == "SATA":
            say("SATA data cable and SATA power connected.")
    elif cat == "psu":
        if not pc.get("case"):
            raise BenchError("add a case first")
        if pc.get("psu"):
            raise BenchError("there is already a PSU: use replace")
        pc["psu"] = {"part": part_id, "switch": "on", "health": "good"}
        say("PSU mounted. Now connect: atx24, eps8 (and gpu-power for a graphics card).")
    elif cat == "gpu":
        need_board(pc)
        if pc.get("gpu"):
            raise BenchError("there is already a graphics card: use replace")
        pc["gpu"] = {"part": part_id, "seated": True, "power": p["pcie8"] == 0}
    elif cat == "misc":
        raise BenchError("use: bench replace cmos CMOS-CR2032   or   bench repaste")
    if st is not None:
        charge(st, pc, part_id, why)
    changed(pc, f"add {part_id}")


def do_remove(pc, target):
    comp, slot = parse_target(target)
    if comp == "ram":
        if slot not in pc.get("ram", {}):
            raise BenchError(f"no RAM in {slot}")
        del pc["ram"][slot]
    elif comp == "storage":
        if slot not in pc.get("storage", {}):
            raise BenchError(f"no drive in {slot}")
        for md, a in pc.get("raid", {}).items():
            if slot in a["members"]:
                say(f"Warning: {slot} was a member of RAID {md}. The array is now missing a disk.")
        del pc["storage"][slot]
    elif comp in ("gpu", "cooler"):
        if not pc.get(comp):
            raise BenchError(f"no {comp}")
        pc[comp] = None
        if comp == "gpu" and pc.get("display", {}).get("cable") == "gpu":
            pc["display"]["cable"] = None
    else:
        raise BenchError("remove what? ram:SLOT | storage:PORT | gpu | cooler")
    changed(pc, f"remove {target}")


def do_replace(st, pc, target, part_id):
    comp, slot = parse_target(target)
    p = P(part_id)
    if comp == "cmos":
        if part_id != "CMOS-CR2032":
            raise BenchError("the CMOS battery is a CMOS-CR2032")
        old = pc["board"].get("cmos_v", 3.0)
        record_replacement(pc, "cmos", f"{old} V cell", old < 2.5)
        pc["board"]["cmos_v"] = 3.0
        pc["bios"] = dict(pc.get("bios_defaults", pc["bios"]))
        charge(st, pc, part_id, "replace cmos")
        say("New CR2032 fitted (3.0 V). The BIOS settings are back to factory defaults: check them with bench bios.")
    elif comp == "psu":
        if p["cat"] != "psu":
            raise BenchError("that is not a PSU")
        old = pc["psu"]
        record_replacement(pc, "psu", old["part"], old.get("health") != "good")
        pc["psu"] = {"part": part_id, "switch": "on", "health": "good"}
        if pc.get("gpu") and P(pc["gpu"]["part"])["pcie8"] > p["pcie8"]:
            pc["gpu"]["power"] = False
            say("Warning: the new PSU doesn't have enough PCIe cables for the graphics card.")
        charge(st, pc, part_id, "replace psu")
        say("Old PSU out, new PSU in. 24-pin, 8-pin CPU and PCIe cables reconnected.")
    elif comp == "ram":
        if p["cat"] != "ram":
            raise BenchError("that is not RAM")
        old = pc.get("ram", {}).get(slot)
        if not old:
            raise BenchError(f"no RAM in {slot}: use bench add")
        if p["type"] != P(pc["board"]["part"])["ram"]:
            raise BenchError(f"the notch doesn't line up: the board takes {P(pc['board']['part'])['ram']}")
        record_replacement(pc, f"ram:{slot}", old["part"], old.get("health") != "good")
        pc["ram"][slot] = {"part": part_id, "seated": True, "health": "good"}
        charge(st, pc, part_id, f"replace ram {slot}")
    elif comp == "storage":
        old = pc.get("storage", {}).get(slot)
        if not old:
            raise BenchError(f"no drive in {slot}: use bench add")
        if p["cat"] != "storage":
            raise BenchError("that is not a drive")
        record_replacement(pc, f"storage:{slot}", old["part"], old.get("health") != "good")
        lost = old.get("userdata") or old.get("os")
        raid_member = any(slot in a["members"] for a in pc.get("raid", {}).values())
        pc["storage"][slot] = {"part": part_id, "health": "good", "os": False, "userdata": False}
        if raid_member:
            pc["storage"][slot]["raid_new"] = True
        charge(st, pc, part_id, f"replace storage {slot}")
        if lost and not raid_member:
            say(c("The new drive is empty. Whatever was on the old drive (Windows, user files) did not come with it.", "33"))
    elif comp in ("gpu", "cooler", "cpu"):
        old = pc.get(comp)
        if not old:
            raise BenchError(f"no {comp} to replace: use bench add")
        if p["cat"] != comp:
            raise BenchError(f"that is not a {comp}")
        if comp == "cpu" and p["socket"] != P(pc["board"]["part"])["socket"]:
            raise BenchError("wrong socket")
        if comp == "cooler" and P(pc["cpu"]["part"])["socket"] not in p["sockets"]:
            raise BenchError("this cooler doesn't fit this socket")
        faulty = (comp == "cooler" and (old.get("paste") != "good" or not old.get("fan", True))) or \
                 (not old.get("seated", True))
        record_replacement(pc, comp, old["part"], faulty)
        new = {"part": part_id, "seated": True}
        if comp == "cooler":
            new.update(fan=True, paste="good")
        if comp == "gpu":
            new["power"] = p["pcie8"] == 0 or (pc.get("psu") and P(pc["psu"]["part"])["pcie8"] >= p["pcie8"])
        pc[comp] = new
        charge(st, pc, part_id, f"replace {comp}")
    else:
        raise BenchError("replace what? psu | ram:SLOT | storage:PORT | gpu | cooler | cpu | cmos")
    changed(pc, f"replace {target} {part_id}")


def do_bios(pc, args):
    b = pc["bios"]
    code, _ = simulate_power(pc)
    if code in ("NO_POWER", "NO_POST", "BEEP_RAM", "BEEP_VIDEO", "NO_SIGNAL"):
        raise BenchError("you can only enter the BIOS setup on a PC that passes POST and shows a picture")
    if not args:
        head("\nUEFI BIOS setup (press Del at start-up)")
        say(f"boot-mode ........ {b['boot_mode']}            (uefi | legacy)")
        say(f"secure-boot ...... {'on' if b['secure_boot'] else 'off'}")
        say(f"tpm .............. {'on' if b['tpm'] else 'off'}              (fTPM / Intel PTT)")
        say(f"xmp .............. {'on' if b['xmp'] else 'off'}              (memory runs at {ram_speed(pc)} MT/s)")
        say(f"virtualization ... {'on' if b['virtualization'] else 'off'}              (Intel VT-x / AMD-V)")
        say(f"boot-order ....... {', '.join(b['boot_order'])}")
        say("Change: bench bios set <key> <value>    e.g. bench bios set boot-order M2_1,SATA1,USB")
        return
    if args[0] == "defaults":
        pc["bios"] = dict(pc.get("bios_defaults", b))
        say("Optimised defaults loaded.")
        changed(pc, "bios defaults")
        return
    if args[0] != "set" or len(args) < 3:
        raise BenchError("usage: bench bios set <key> <value>")
    key, val = args[1].lower(), args[2]
    onoff = {"on": True, "off": False, "enabled": True, "disabled": False}
    if key == "boot-mode":
        if val not in ("uefi", "legacy"):
            raise BenchError("boot-mode is uefi or legacy")
        b["boot_mode"] = val
        if val == "legacy":
            b["secure_boot"] = False
    elif key in ("secure-boot", "tpm", "xmp", "virtualization"):
        if val.lower() not in onoff:
            raise BenchError(f"{key} is on or off")
        if key == "secure-boot" and onoff[val.lower()] and b["boot_mode"] != "uefi":
            raise BenchError("Secure Boot needs boot-mode uefi")
        b[key.replace("-", "_")] = onoff[val.lower()]
    elif key == "boot-order":
        order = [x.strip().upper() for x in val.split(",") if x.strip()]
        b["boot_order"] = order
    else:
        raise BenchError("keys: boot-mode, secure-boot, tpm, xmp, virtualization, boot-order")
    say(f"Saved: {key} = {val}  (F10, Save & Exit)")
    changed(pc, f"bios {key} {val}")


def do_clone(pc, src, dst):
    s = pc.get("storage", {}).get(src.upper())
    d = pc.get("storage", {}).get(dst.upper())
    if not s or not d:
        raise BenchError("both drives must be installed: bench clone <from-port> <to-port>")
    if s.get("health") == "dead":
        raise BenchError(f"{src} is not detected: nothing can be copied from it. Restore from a backup instead.")
    if P(d["part"])["gb"] < 300:
        raise BenchError("the destination is too small for the 300 GB in use")
    slow = " Took 3 h 40 min because of read errors (retries) on the failing drive." if s.get("health") == "failing" else ""
    d["os"], d["userdata"] = s.get("os", False), s.get("userdata", False)
    d["cloned_from"] = src.upper()
    say(f"Cloned {src.upper()} -> {dst.upper()}: Windows and user files copied.{slow}")
    changed(pc, f"clone {src} {dst}")


def do_install_os(pc, port):
    d = pc.get("storage", {}).get(port.upper())
    if not d:
        raise BenchError(f"no drive in {port}")
    code, _ = simulate_power(pc)
    if code in ("NO_POWER", "NO_POST", "BEEP_RAM", "BEEP_VIDEO", "NO_SIGNAL"):
        raise BenchError("Windows Setup needs a PC that POSTs and shows a picture")
    b = pc["bios"]
    problems = []
    if b["boot_mode"] != "uefi":
        problems.append("the PC must boot in UEFI mode (not legacy/CSM)")
    if not b["secure_boot"]:
        problems.append("Secure Boot must be enabled")
    if not b["tpm"]:
        problems.append("TPM 2.0 must be enabled")
    if ram_total(pc) < 4:
        problems.append("at least 4 GB of RAM")
    if P(d["part"])["gb"] < 64:
        problems.append("a drive of at least 64 GB")
    if problems:
        bad("Windows Setup: 'This PC can't run Windows 11'")
        for p in problems:
            say(f"   - {p}")
        return
    d["os"] = True
    order = [port.upper()] + [x for x in b["boot_order"] if x != port.upper()]
    b["boot_order"] = order
    ok(f"Windows 11 installed on {port.upper()}; it is now first in the boot order.")
    changed(pc, f"install-os {port}")


# --------------------------------------------------------------------------- RAID
def raid_capacity(level, sizes):
    n, m = len(sizes), min(sizes)
    return {0: n * m, 1: m, 5: (n - 1) * m, 10: n // 2 * m}[level]


def raid_state(pc, md):
    a = pc["raid"][md]
    bad_members = [p for p in a["members"]
                   if p not in pc.get("storage", {}) or pc["storage"][p].get("health") == "dead"
                   or pc["storage"][p].get("raid_new")]
    tol = {0: 0, 1: len(a["members"]) - 1, 5: 1, 10: 1}[a["level"]]
    if not bad_members:
        return "OPTIMAL", bad_members
    if len(bad_members) <= tol:
        return "DEGRADED", bad_members
    return "FAILED", bad_members


def do_raid(pc, args):
    b = need_board(pc)
    if not b.get("raid"):
        raise BenchError("this motherboard has no RAID controller")
    pc.setdefault("raid", {})
    sub = args[0] if args else "status"
    if sub == "status":
        if not pc["raid"]:
            say("No RAID arrays. Create one: bench raid create md1 1 SATA4 SATA5")
        for md, a in pc["raid"].items():
            stt, badm = raid_state(pc, md)
            sizes = [P(pc["storage"][p]["part"])["gb"] for p in a["members"] if p in pc.get("storage", {})]
            cap = raid_capacity(a["level"], sizes) if sizes else 0
            col = {"OPTIMAL": "32", "DEGRADED": "33", "FAILED": "31"}[stt]
            say(f"{md}: RAID {a['level']}  {c(stt, col)}  usable {cap / 1000:.1f} TB")
            for p in a["members"]:
                d = pc.get("storage", {}).get(p)
                if not d:
                    st_ = "MISSING"
                elif d.get("health") == "dead":
                    st_ = "FAILED"
                elif d.get("raid_new"):
                    st_ = "NEW DISK, not in array yet (run: bench raid rebuild " + md + ")"
                else:
                    st_ = "online"
                say(f"   {p:<6} {P(d['part'])['name'] if d else '':<44} {st_}")
        return
    if sub == "create":
        if len(args) < 4:
            raise BenchError("usage: bench raid create md1 <0|1|5|10> PORT PORT [PORT...]")
        md, level, ports = args[1], int(args[2]), [x.upper() for x in args[3:]]
        if md in pc["raid"]:
            raise BenchError(f"{md} already exists")
        need = {0: 2, 1: 2, 5: 3, 10: 4}.get(level)
        if need is None:
            raise BenchError("levels: 0, 1, 5, 10")
        if len(ports) < need or (level == 10 and len(ports) % 2):
            raise BenchError(f"RAID {level} needs at least {need} disks" + (" (an even number)" if level == 10 else ""))
        for p in ports:
            if p not in pc.get("storage", {}):
                raise BenchError(f"no disk in {p}")
            if any(p in a["members"] for a in pc["raid"].values()):
                raise BenchError(f"{p} already belongs to an array")
            if pc["storage"][p].get("userdata") or pc["storage"][p].get("os"):
                raise BenchError(f"{p} holds data: creating an array would wipe it")
        pc["raid"][md] = {"level": level, "members": ports}
        sizes = [P(pc["storage"][p]["part"])["gb"] for p in ports]
        ok(f"Created {md}: RAID {level} on {', '.join(ports)}, usable {raid_capacity(level, sizes) / 1000:.1f} TB")
    elif sub == "rebuild":
        md = args[1] if len(args) > 1 else "md0"
        if md not in pc["raid"]:
            raise BenchError(f"no array {md}")
        stt, badm = raid_state(pc, md)
        new = [p for p in badm if pc.get("storage", {}).get(p, {}).get("raid_new")]
        if not new:
            raise BenchError("nothing to rebuild onto: replace the failed disk first (bench replace storage:PORT PART)")
        if stt == "FAILED":
            raise BenchError("too many disks are gone: the array has failed and the data is lost. Restore from backup.")
        for p in new:
            pc["storage"][p].pop("raid_new", None)
        ok(f"Rebuilding {md} onto {', '.join(new)}... 100% (simulated: 6 h 10 min). Array OPTIMAL.")
    elif sub == "delete":
        md = args[1] if len(args) > 1 else ""
        if md not in pc["raid"]:
            raise BenchError(f"no array {md}")
        del pc["raid"][md]
        say(f"Deleted {md}. Its data is gone.")
    else:
        raise BenchError("bench raid status | create | rebuild | delete")
    changed(pc, "raid " + " ".join(args))


# =========================================================================== faults (shared with the marker)
def fault_fixed(pc, fault):
    kind, _, arg = fault.partition(":")
    if kind == "ram_unseated":
        r = pc.get("ram", {}).get(arg)
        return bool(r) and r.get("seated", True)
    if kind == "ram_bad":
        r = pc.get("ram", {}).get(arg)
        return bool(r) and r.get("health") == "good" and r.get("seated", True)
    if kind == "psu_dead":
        return bool(pc.get("psu")) and pc["psu"].get("health") == "good"
    if kind == "display_on_board":
        return pc.get("display", {}).get("cable") == "gpu"
    if kind == "dust":
        return pc.get("case", {}).get("dust", 0) == 0
    if kind == "paste_dry":
        return pc.get("cooler", {}).get("paste") == "good"
    if kind == "cmos_low":
        return pc.get("board", {}).get("cmos_v", 3.0) >= 2.9
    if kind == "front_panel":
        return pc.get("front_panel", True)
    if kind == "cpu_fan":
        return pc.get("cooler", {}).get("fan", True)
    if kind == "gpu_power":
        return bool(pc.get("gpu")) and pc["gpu"].get("power", True)
    if kind == "disk_failing":
        dev = boot_device(pc)
        if not dev:
            return False
        d = pc["storage"][dev]
        return d.get("health") == "good" and d.get("userdata") and d.get("os")
    if kind == "raid_degraded":
        return arg in pc.get("raid", {}) and raid_state(pc, arg)[0] == "OPTIMAL"
    if kind == "raid_new":                      # raid_new:md1/1/4000  -> name/level/min size
        md, level, size = arg.split("/")
        a = pc.get("raid", {}).get(md)
        if not a or a["level"] != int(level) or raid_state(pc, md)[0] != "OPTIMAL":
            return False
        sizes = [P(pc["storage"][p]["part"])["gb"] for p in a["members"]]
        return raid_capacity(a["level"], sizes) >= int(size)
    if kind == "boot_order":
        return boot_device(pc) is not None
    raise ValueError(fault)


def verified(pc, needs_stress=False):
    f = pc.get("flags", {})
    lp, ls = f.get("last_power", {}), f.get("last_stress", {})
    ch = f.get("changed_at", "")
    good_power = lp.get("ok") and lp.get("t", "") >= ch
    if not needs_stress:
        return bool(good_power)
    return bool(good_power and ls.get("ok") and ls.get("t", "") >= ch)


def build_report(pc):
    """Lab 2 requirements -> {name: bool}"""
    b = pc.get("bios", {})
    rep = {}
    lp = pc.get("flags", {}).get("last_power", {})
    rep["Windows 11 installed and booting (UEFI + Secure Boot + TPM)"] = (
        bool(boot_device(pc)) and b.get("boot_mode") == "uefi" and b.get("secure_boot") and b.get("tpm")
        and lp.get("code") == "BOOT_OK")
    rep["CPU with at least 8 cores"] = bool(pc.get("cpu")) and P(pc["cpu"]["part"])["cores"] >= 8
    sticks = [P(r["part"]) for r in pc.get("ram", {}).values()] if pc.get("ram") else []
    rep["At least 32 GB RAM, dual-channel, at rated speed"] = (
        ram_total(pc) >= 32 and channel_mode(pc) == "dual-channel" and sticks
        and ram_speed(pc) == min(s["speed"] for s in sticks))
    dev = boot_device(pc)
    big_hdd = any(P(d["part"])["kind"] == "HDD" and P(d["part"])["gb"] >= 2000 for d in pc.get("storage", {}).values())
    rep["Boots from an NVMe SSD of 1 TB or more, plus a 2 TB+ archive hard drive"] = (
        bool(dev) and P(pc["storage"][dev]["part"])["bus"] == "NVMe" and P(pc["storage"][dev]["part"])["gb"] >= 1000 and big_hdd)
    g = pc.get("gpu")
    rep["Dedicated graphics card, powered, with the monitor on it"] = (
        bool(g) and g.get("power", True) and pc.get("display", {}).get("cable") == "gpu")
    ls = pc.get("flags", {}).get("last_stress", {})
    psu_ok = bool(pc.get("psu")) and power_draw(pc) <= 0.8 * P(pc["psu"]["part"])["watts"]
    rep["PSU load at most 80% and a passed stress test"] = psu_ok and ls.get("code") == "STRESS_OK"
    return rep


# =========================================================================== init
def init_lab(lab, scenario_file, force=False):
    path = state_path(lab)
    if os.path.exists(path) and not force:
        return
    sc = json.load(open(scenario_file))["bench"]
    st = {"lab": int(lab), "created": now(), "spent": 0, "budget": sc.get("budget", 0),
          "pcs": sc["pcs"], "tickets": sc["tickets"], "current": sc.get("current") or list(sc["pcs"])[0], "log": []}
    for pc in st["pcs"].values():
        pc.setdefault("bios_defaults", dict(pc.get("bios", {})))
        pc.setdefault("flags", {})
        for t in st["tickets"]:
            t.setdefault("status", "open")
            t.setdefault("steps", {})
    save(st, lab)


# =========================================================================== CLI
def main(argv):
    args = argv[1:]
    if args and args[0] == "--init":
        init_lab(int(args[1]), args[2], force="--force" in args)
        return 0
    if args and args[0] in ("help", "-h", "--help"):
        print(__doc__)
        return 0
    try:
        st, lab = load()
    except BenchError as e:
        print(c(f"bench: {e}", "31"))
        return 1
    pc = pc_of(st)
    cmd = args[0] if args else ""
    rest = args[1:]
    line = "bench " + " ".join(args)
    result = ""
    try:
        if cmd == "":
            overview(st)
        elif cmd == "tickets":
            for t in st["tickets"]:
                say(f"[{t['id']}] {t['status'].upper():<6} {t['pc']}: {t['title']}")
        elif cmd == "ticket":
            t = next((t for t in st["tickets"] if t["id"].lower() == (rest[0] if rest else "").lower()), None)
            if not t:
                raise BenchError("which ticket? bench tickets")
            show_ticket(t)
        elif cmd == "pc":
            if not rest or rest[0] not in st["pcs"]:
                raise BenchError(f"which PC? {', '.join(st['pcs'])}")
            st["current"] = rest[0]
            say(f"{rest[0]} is now on your bench.")
            describe(pc_of(st))
        elif cmd == "inspect" or cmd == "status":
            describe(pc)
        elif cmd == "power":
            code, obs = simulate_power(pc)
            head(f"\nPower button pressed on {pc['name']}:")
            for o in obs:
                say(o)
            okay = code.startswith("BOOT")
            pc.setdefault("flags", {})["last_power"] = {"t": now(), "code": code, "ok": okay}
            result = code
        elif cmd == "stress":
            code, obs = simulate_stress(pc)
            for o in obs:
                say(o)
            pc.setdefault("flags", {})["last_stress"] = {"t": now(), "code": code, "ok": code in ("STRESS_OK", "STRESS_WARN")}
            if code != "NOT_BOOTED":                    # it booted before the test started
                pcode, _ = simulate_power(pc)
                pc["flags"]["last_power"] = {"t": now(), "code": pcode, "ok": pcode.startswith("BOOT")}
            result = code
        elif cmd == "info":
            code, _ = simulate_power(pc)
            if not code.startswith("BOOT"):
                raise BenchError("Windows has to be running: bench power")
            b = pc["bios"]
            head(f"\nSystem information: {pc['name']}")
            say(f"Processor ....... {P(pc['cpu']['part'])['name']}")
            say(f"Memory .......... {ram_total(pc)} GB, {channel_mode(pc)}, {ram_speed(pc)} MT/s")
            for port, d in sorted(pc.get("storage", {}).items()):
                if d.get("health") != "dead":
                    say(f"Disk ............ {port}: {P(d['part'])['name']}" + ("  (Windows)" if d.get("os") else ""))
            say(f"Graphics ........ {P(pc['gpu']['part'])['name'] if pc.get('gpu') else 'Integrated graphics'}")
            say(f"BIOS mode ....... {b['boot_mode'].upper()}   Secure Boot: {'on' if b['secure_boot'] else 'off'}   TPM 2.0: {'ready' if b['tpm'] else 'not found'}")
            say(f"Virtualization .. {'enabled' if b['virtualization'] else 'disabled in firmware'}")
            say(f"Estimated power . {power_draw(pc)} W of {P(pc['psu']['part'])['watts']} W")
        elif cmd == "test":
            if not rest:
                raise BenchError("test what? outlet | psu | cmos | ram | disk [port] | temps | monitor")
            result = str(do_test(st, pc, rest[0], rest[1] if len(rest) > 1 else None))
        elif cmd in ("connect", "disconnect"):
            if not rest:
                raise BenchError(f"{cmd} what?")
            do_connect(pc, rest[0], cmd == "connect")
            say(f"{'Connected' if cmd == 'connect' else 'Disconnected'}: {rest[0]}")
        elif cmd == "switch":
            if len(rest) < 2 or rest[0] != "psu" or rest[1] not in ("on", "off"):
                raise BenchError("usage: bench switch psu on|off")
            pc["psu"]["switch"] = rest[1]
            changed(pc, f"psu switch {rest[1]}")
            say(f"PSU rocker switch: {rest[1].upper()}")
        elif cmd == "reseat":
            do_reseat(pc, rest[0] if rest else "")
        elif cmd == "clean":
            was = pc.get("case", {}).get("dust", 0)
            pc["case"]["dust"] = 0
            if was:
                pc.setdefault("replaced", []).append({"comp": "clean", "was_faulty": True, "t": now()})
            say("PC powered off and unplugged, taken outside, compressed air through the heatsink, fans (held still) and filters. Clean.")
            changed(pc, "clean")
        elif cmd == "repaste":
            if not pc.get("cooler"):
                raise BenchError("no cooler")
            was = pc["cooler"].get("paste")
            pc["cooler"]["paste"] = "good"
            pc["cooler"]["seated"] = True
            charge(st, pc, "PASTE", "repaste")
            record_replacement(pc, "paste", was, was != "good")
            say("Cooler off, old paste cleaned with isopropyl alcohol, pea-sized dot of new paste, cooler back on, fan cable back on.")
            pc["cooler"]["fan"] = True
            changed(pc, "repaste")
        elif cmd == "replace":
            if len(rest) < 2 and not (rest and rest[0] == "cmos"):
                raise BenchError("usage: bench replace <part:slot> <PART-ID>")
            do_replace(st, pc, rest[0], rest[1] if len(rest) > 1 else "CMOS-CR2032")
            ok(f"Replaced {rest[0]}.")
        elif cmd == "add":
            if not rest:
                raise BenchError("usage: bench add <PART-ID> [slot]")
            install(pc, rest[0], rest[1] if len(rest) > 1 else None, st, "add")
            ok(f"Installed {P(rest[0])['name']}" + (f" in {rest[1].upper()}" if len(rest) > 1 else "") +
               f"  (GHS {P(rest[0])['price']:,})")
        elif cmd == "remove":
            do_remove(pc, rest[0] if rest else "")
            ok(f"Removed {rest[0]}.")
        elif cmd == "bios":
            do_bios(pc, rest)
        elif cmd == "clone":
            if len(rest) < 2:
                raise BenchError("usage: bench clone <from-port> <to-port>")
            do_clone(pc, rest[0], rest[1])
        elif cmd == "install-os":
            if not rest:
                raise BenchError("usage: bench install-os <port>")
            do_install_os(pc, rest[0])
        elif cmd == "raid":
            do_raid(pc, rest)
        elif cmd == "parts":
            cat = rest[0].lower() if rest else None
            for pid, p in PARTS.items():
                if cat and p["cat"] != cat:
                    continue
                say(f"{pid:<16} GHS {p['price']:>6,}  {p['name']}")
            if not cat:
                say("(filter: bench parts motherboard|cpu|cooler|ram|storage|psu|gpu|case|misc)")
        elif cmd == "manual":
            b = need_board(pc)
            head(f"\nManual: {b['name']}")
            say(f"CPU socket: {b['socket']}   Memory: {b['ram']}   Form factor: {b['form']}")
            say(f"Memory slots: {', '.join(b['slots'])}.  With two sticks, use A2 + B2 for dual-channel.")
            say(f"M.2 slots: {', '.join(b['m2'])}   SATA ports: {', '.join(b['sata'])}" + ("   RAID: 0/1/5/10" if b.get("raid") else ""))
            say("Beep codes: 1 short = POST OK  |  long repeating = memory  |  1 long 3 short = video")
            say("Debug LEDs (CPU / DRAM / VGA / BOOT): the one that stays lit shows where start-up stopped.")
        elif cmd == "step":
            if len(rest) < 2 or not rest[0].isdigit() or int(rest[0]) not in STEP_NAMES:
                raise BenchError('usage: bench step <1-6> "what you did"')
            t = next((t for t in st["tickets"] if t["pc"] == st["current"] and t["status"] == "open"), None)
            if not t:
                raise BenchError("no open ticket for the PC on your bench")
            t["steps"][rest[0]] = " ".join(rest[1:])
            ok(f"{t['id']} step {rest[0]} ({STEP_NAMES[int(rest[0])]}) recorded.")
        elif cmd == "note":
            st.setdefault("notes", []).append({"t": now(), "pc": st["current"], "text": " ".join(rest)})
            ok("Note added to the job card.")
        elif cmd == "close":
            if len(rest) < 2:
                raise BenchError('usage: bench close T1 "what was wrong and what you did"')
            t = next((t for t in st["tickets"] if t["id"].lower() == rest[0].lower()), None)
            if not t:
                raise BenchError("no such ticket")
            tpc = st["pcs"][t["pc"]]
            if not verified(tpc, t.get("needs_stress", False)):
                raise BenchError("verify first: power the PC on (and run bench stress for heat/power problems) after your last change")
            t["status"], t["resolution"], t["closed_at"] = "closed", " ".join(rest[1:]), now()
            ok(f"{t['id']} closed.")
        elif cmd == "cost":
            say(f"Spent so far: GHS {st.get('spent', 0):,}" + (f" of GHS {st['budget']:,}" if st.get("budget") else ""))
            for p in st.get("purchases", []):
                say(f"   {p['pc']:<6} {p['part']:<16} GHS {p['price']:>6,}  ({p['for']})")
        else:
            raise BenchError(f"unknown command '{cmd}'. Try: bench help")
    except BenchError as e:
        print(c(f"  bench: {e}", "31"))
        result = f"error: {e}"
    log(st, line, result)
    save(st, lab)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
