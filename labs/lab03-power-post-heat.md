# Lab 3 · Power, POST and heat: four job cards

| | |
|---|---|
| **CompTIA A+ objectives** | Core 1 5.2 Troubleshoot motherboards, RAM, CPU and power (no power, POST beeps, no display, overheating, shutdowns, date/time resets) · Core 1 3.6 power supplies · 3.5 CMOS battery |
| **Time** | 2.5 hours |
| **You will be able to** | follow the power chain, read POST symptoms, use a PSU tester and multimeter, diagnose overheating, and fix four common faults without wasting parts |

```bash
labctl hello 3
labctl start-lab 3
bench
```

Four PCs, four job cards (T1-T4). Switch between them with `bench pc PC-2` and so on. For each ticket: **reproduce → theory → test → fix → verify → close.** Recording `bench step` lines isn't marked in this lab, but it's good practice.

---

## Part A · The power chain

![Power chain](img/lab03-power-chain.svg)

> **Know-how card: "no power" troubleshooting**
> - **What it is:** power travels a chain: wall outlet → cable → PSU switch → PSU → 24-pin/8-pin → power button (front panel) → POST.
> - **How:** start at the wall and test each link. The first link that fails is your fault.
> - **Tools:** outlet tester, **PSU tester** (plugs into the 24-pin and shows each rail: +12 V, +5 V, +3.3 V, -12 V, +5 VSB and *Power Good*), multimeter.
> - **Analogy:** no water from the tap. Check the mains valve, then the pipe, then the tap, in order, instead of digging up the garden.

### T1 · "Completely dead" (PC-1)

```bash
bench pc PC-1
bench ticket T1
bench power
bench test outlet
bench inspect
bench test psu
```

**What you should see:** the outlet reads 230 V and the cables are connected, but the PSU tester shows **+12 V 0.00, +5 V 0.00**... with only +5 VSB alive, and *Power Good: FAIL*.

Replace the failed part with the same model, then verify and close:

```bash
bench replace psu PSU-450B
bench power
bench close T1 "PSU failed (all rails 0 V on tester, outlet OK). Replaced with PSU-450B. Boots normally."
```

> ⚠️ **Never open a PSU.** Its capacitors can hold a lethal charge even when it's unplugged. A failed PSU is replaced as a whole unit.

---

## Part B · POST and display

![POST symptoms](img/lab03-post.svg)

### T2 · "Fans run but No signal" (PC-2)

```bash
bench pc PC-2
bench ticket T2
bench power
```

**What you should see:** *One short beep: POST passed*, but the monitor says *No signal*. POST passing means the CPU, RAM and graphics are fine. So where is the picture going? Use `bench inspect` and `bench test monitor`, form a theory and fix it with a `bench connect ...` command. It costs nothing.

> **Tip:** when a PC has a graphics card, the motherboard's own video ports are usually **switched off**. A monitor plugged into the board's HDMI port shows nothing.

### T4 · "Clock always wrong" (PC-4)

```bash
bench pc PC-4
bench ticket T4
bench power
bench test cmos
```

> **Know-how card: the CMOS battery**
> - **What it is:** a CR2032 coin cell that keeps the real-time clock running and the firmware settings saved while the PC is unplugged.
> - **Symptoms when it's flat:** wrong date/time at every start-up (often a year like 2009), *"CMOS checksum error - defaults loaded"*, and lost BIOS settings (boot order, XMP...).
> - **Fix:** replace the battery, then **re-check the BIOS settings**, because they return to defaults.

Fix it, check `bench bios`, verify and close.

---

## Part C · Heat

![Heat path](img/lab03-heat.svg)

### T3 · "Switches itself off during long Zoom lectures" (PC-3)

```bash
bench pc PC-3
bench ticket T3
bench power             # starts fine...
bench stress            # ...but what about under load?
bench test temps
bench inspect
```

> **Know-how card: overheating**
> - **Symptoms:** loud fans, slowness under load (*thermal throttling*), sudden shutdowns without a blue screen, worse on hot afternoons and after long use.
> - **Causes:** dust clogging the heatsink and fans, thermal paste dried out (it needs replacing every few years), a fan cable unplugged, a cooler too small for the CPU, blocked case vents.
> - **Analogy:** wearing a winter coat to run in the Accra midday sun. The engine is fine; the cooling isn't.
> - **Laptops** overheat even faster: one small fan and a thin heat pipe (see the laptop exploded view in Lab 1). Never block the vents on a bed or a lap cushion.

There may be **more than one cause**. After each fix, run `bench stress` again and watch the temperature. When it passes: `bench power`, `bench stress`, `bench close T3 "..."`.

> **Preventive measure (methodology step 5):** what would you advise so this doesn't happen again in this dusty lecture hall? Put it in your answers.

---

## Part D · Cost check

```bash
bench cost
```

The ideal total for all four tickets is **GHS 670**: one PSU (600), one tube of paste (40) and one CMOS battery (30). Anything above that is parts replaced without proof.

---

## Windows corner

| Symptom | Where to look in Windows |
|---|---|
| Unexpected shutdowns | Event Viewer → Windows Logs → System → *Kernel-Power 41* |
| Temperature / throttling | the vendor's utility, HWMonitor; Task Manager CPU speed dropping under load |
| BIOS date and settings | `msinfo32` → BIOS Version/Date; enter Setup with Del / F2 at boot |

---

## Questions

Write your answers in `my-work/answers/lab03.md`.

**Q1.** For T1, why did you test the outlet **before** opening the case? Which methodology step is "question the obvious"?

**Q2.** What does the +5 VSB rail do, and why could the motherboard's standby LED be on while the PC still won't start?

**Q3.** For T2, explain why POST passed but there was no picture.

**Q4.** For T3, which causes did you find? What happened when you fixed only one of them? Give one preventive measure.

**Q5.** For T4, why did the boot order need checking after the battery was replaced?

**Q6.** Match each symptom to its most likely cause: (a) long repeating beeps, (b) 1 long + 3 short beeps, (c) "CPU Fan Error", (d) no fans, no lights, (e) shuts down only under heavy load.

---

## Key terms

| Term | Meaning |
|---|---|
| PSU tester | Device that loads a PSU and shows each rail voltage and Power Good |
| Power Good (PG) | Signal from the PSU saying its voltages are stable |
| Thermal throttling | CPU slowing itself down to reduce heat |
| Thermal paste | Compound that fills the microscopic gaps between CPU and cooler |
| CMOS / RTC battery | Coin cell keeping the clock and firmware settings |

## Finish

```bash
labctl check 3
labctl submit 3
```
