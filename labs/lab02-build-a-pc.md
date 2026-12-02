# Lab 2 · Build a PC: compatibility, power and firmware

| | |
|---|---|
| **CompTIA A+ objectives** | Core 1 3.2 RAM types and channels · 3.4 storage · 3.5 motherboards, CPUs, BIOS/UEFI settings (boot order, TPM, Secure Boot, XMP, virtualization) · 3.6 power supplies |
| **Time** | 2.5 hours |
| **You will be able to** | choose compatible parts, size a power supply, assemble and cable a PC in the right order, configure UEFI settings and install Windows 11 |

```bash
labctl hello 2
labctl start-lab 2
bench ticket B1
```

You have an **empty bench**, a **parts catalogue** and a **GHS 20,000 budget**. The Media Unit needs a 4K video-editing workstation. Read the requirements on the job card carefully: the marker checks every one.

---

## Part A · Plan before you buy

![Compatibility chain](img/lab02-compatibility.svg)

> **Know-how card: compatibility**
> - **What it is:** parts must agree on **form factor** (case ↔ board), **socket** (board ↔ CPU), **memory type** (board ↔ RAM), **slots and ports** (M.2 vs SATA), **cooling** (cooler ↔ CPU heat) and **power** (PSU ↔ everything).
> - **When you use it:** every build and every upgrade. "Will this RAM work in my PC?" is a daily help-desk question.
> - **Analogy:** buying parts for a car. A Toyota wheel doesn't fit a Mercedes hub, however good the wheel is.

```bash
bench parts motherboard
bench parts cpu
bench parts ram
bench parts storage
bench parts psu
bench parts gpu
bench parts cooler
bench parts case
```

In `my-work/answers/lab02.md`, fill in your **parts plan table** (part, why, price) **before** you add anything. Check it against the chain above and the budget.

> **Hint:** the requirements say *"kept cool under full load"*. Look at each CPU's watts and each cooler's capacity. A powerful CPU on a cheap cooler will pass the first power-on and fail the stress test.

---

## Part B · Power: how big a PSU?

![Power budget](img/lab02-power-budget.svg)

> **Know-how card: sizing a PSU**
> - **How:** add up the parts' full-load watts (CPU + GPU + about 50 W for the board and fans + a few W per RAM stick and drive). Then **PSU watts ≥ total ÷ 0.8**, so the PSU runs at 80% or less.
> - **Also check:** connectors. The 24-pin ATX, the 8-pin EPS for the CPU, enough **PCIe 8-pin** cables for the graphics card, and SATA power for SATA drives.
> - **Efficiency:** *80 PLUS Bronze/Gold* = how much of the wall power becomes useful DC. Gold wastes less as heat.

Write your power calculation in the answers file (Q2).

---

## Part C · Assemble in a sensible order

![Desktop exploded view: build order](img/anatomy-desktop.svg)

Follow the numbers in the exploded view. Real technicians fit the CPU, cooler and RAM onto the board **outside the case** first (it's easier and safer), then mount the board on its stand-offs:

```bash
bench add CASE-...
bench add MB-...                # motherboard into the case
bench add CPU-...               # CPU into the socket (it will refuse the wrong socket)
bench add COOL-...              # cooler on top (paste is pre-applied)
bench add RAM-... A2            # read the manual: which slots for two sticks?
bench add RAM-... B2
bench add SSD-NVME-... M2_1
bench add HDD-SATA-... SATA1
bench add PSU-...
bench add GPU-...
bench manual
```

Now the cables. Nothing is connected yet:

```bash
bench connect atx24          # 24-pin main power
bench connect eps8           # 8-pin CPU power (top-left of the board)
bench connect front-panel    # power button, reset, LEDs
bench connect cpu-fan        # cooler fan -> CPU_FAN header
bench connect gpu-power      # PCIe power to the graphics card
bench connect display-gpu    # monitor cable into the GRAPHICS CARD, not the motherboard
bench inspect
bench power
```

**What you should see:** fans, one short beep, then *"Reboot and select proper boot device"*. The hardware works, but there's no operating system yet.

---

## Part D · Firmware (UEFI) settings and Windows 11

> **Know-how card: BIOS/UEFI settings**
>
> | Setting | What it does | Why you'd change it |
> |---|---|---|
> | Boot mode UEFI / legacy (CSM) | how the firmware starts the OS | Windows 11 needs UEFI + GPT |
> | Secure Boot | only boots signed boot loaders | blocks bootkits; required by Windows 11 |
> | TPM (fTPM / PTT) | chip that stores encryption keys | BitLocker, Windows Hello; required by Windows 11 |
> | XMP / EXPO | runs RAM at its rated speed | otherwise DDR5-5600 runs at 4800 |
> | Virtualization (VT-x / AMD-V) | lets the CPU run VMs efficiently | Hyper-V, VirtualBox, WSL, Docker |
> | Boot order | which drive is tried first | after installing an OS, or to boot from USB |
>
> **Analogy:** the firmware is the building's caretaker who unlocks the doors in the morning. These settings are his checklist.

```bash
bench bios
bench install-os M2_1           # try it: read why Windows Setup refuses
bench bios set secure-boot on
bench bios set tpm on
bench bios set xmp on
bench bios set virtualization on
bench install-os M2_1
bench power
bench info
```

**What you should see in `bench info`:** 32 GB dual-channel at the RAM's rated speed, BIOS mode UEFI, Secure Boot on, TPM 2.0 ready.

---

## Part E · Stress test and hand-over

```bash
bench stress
```

If it fails, read the message. Was it heat or power? Fix it (`bench replace ...`), `bench power`, and `bench stress` again. Then check the bill and close the job:

```bash
bench cost
bench close B1 "Built: <short spec>. Stress test passed at <temp> °C, PSU load <x>%."
```

---

## Windows corner

| Task | Windows |
|---|---|
| Check TPM | `tpm.msc` |
| Check Secure Boot / BIOS mode | `msinfo32` → *Secure Boot State*, *BIOS Mode* |
| RAM speed and slots used | Task Manager → Performance → Memory |
| Is virtualization on? | Task Manager → Performance → CPU → *Virtualization: Enabled* |

---

## Questions

Write your answers in `my-work/answers/lab02.md`.

**Q1.** Your parts plan table: part ID, why you chose it, price. Total cost.

**Q2.** Show your PSU calculation: total watts, ÷ 0.8, the PSU you chose and its load percentage. How many PCIe 8-pin cables does your graphics card need?

**Q3.** Name two compatibility mistakes the bench refused to let you make, and one it let you make that only showed up later. Why are some mistakes "physical" and others not?

**Q4.** Why did we put the two RAM sticks in A2 and B2, not A1 and A2? What would `bench info` show the other way round?

**Q5.** Windows Setup first said "This PC can't run Windows 11". List each reason and the setting that fixed it.

**Q6.** What does XMP/EXPO do, and why is it off by default?

**Q7.** A customer asks for a 300 W PSU "because the old one was 300 W" for a PC with an RTX 4070. What do you tell them, using numbers?

---

## Key terms

| Term | Meaning |
|---|---|
| Form factor | Board/case size standard: ATX, micro-ATX, mini-ITX |
| Socket | CPU mounting type: LGA1700 (Intel), AM5 / AM4 (AMD) |
| Dual-channel | Two memory channels used together: roughly double the bandwidth |
| UEFI / CSM | Modern firmware / legacy-BIOS compatibility mode |
| TPM 2.0 | Trusted Platform Module: hardware key storage |
| 80 PLUS | PSU efficiency certification (Bronze, Silver, Gold, Platinum, Titanium) |

## Finish

```bash
labctl check 2
labctl submit 2
```
