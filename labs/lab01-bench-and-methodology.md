# Lab 1 · The repair bench and the troubleshooting methodology

| | |
|---|---|
| **CompTIA A+ objectives** | Core 1 5.1 Troubleshooting methodology · Core 1 3.x hardware components (overview) · Core 1 4.1 virtualization (first look) |
| **Time** | 2 hours |
| **You will be able to** | name the parts inside a PC and where they connect, apply the six-step troubleshooting methodology, use the repair bench, and inspect a real (virtual) computer from the command line |

```bash
labctl hello 1
labctl start-lab 1
```

---

## Part A · Inside a PC

![Motherboard map](img/lab01-motherboard.svg)

> **Know-how card: the main components**
> - **What they are:**
>
>   | Part | Job | Analogy |
>   |---|---|---|
>   | CPU | does the calculations | the chef |
>   | RAM | fast, temporary workspace (lost at power-off) | the kitchen counter |
>   | Storage (SSD/HDD) | keeps files when power is off | the pantry |
>   | Motherboard | connects everything | the kitchen itself: walls, pipes, wiring |
>   | PSU | turns wall AC into the DC voltages the parts use | the gas and electricity supply |
>   | GPU | draws the picture (built into the CPU, or a separate card) | the waiter who presents the food |
>   | BIOS/UEFI firmware + CMOS battery | starts the PC and remembers its settings | the opening checklist pinned to the door |
> - **When you use this:** every hardware job starts with knowing what you're looking at.

### The same parts, lifted apart

![Desktop exploded view](img/anatomy-desktop.svg)

> **How to read an exploded view:** every part is lifted straight up (or out) from the place it plugs in, and the dashed lines show where it goes back. Engineers and repair manuals use these drawings because you can see *every* part and *where* it connects at once. The numbers are a sensible build order, which you'll follow in Lab 2.

### Inside a laptop: same jobs, different shapes

![Laptop exploded view](img/anatomy-laptop.svg)

> **Know-how card: desktop vs laptop**
>
> | | Desktop | Laptop |
> |---|---|---|
> | RAM | DIMM (long stick) | **SO-DIMM** (short), or soldered to the board |
> | Storage | M.2, 2.5" or 3.5" SATA | **M.2** (2280, 2242 or 2230 long), rarely 2.5" SATA |
> | CPU / GPU | in a socket / on a card: upgradable | usually **soldered**: not upgradable |
> | Power | PSU inside | external charger (AC adapter) + **Li-ion battery** |
> | Cooling | big heatsink + case fans | small fan + **heat pipe**: dust clogs it fast |
> | Opening it | side panel, a few screws | bottom cover, many screws of **different lengths**, plastic clips |
> - **Safety:** disconnect the battery before touching anything inside. A **swollen battery** (lifted touchpad, bulging bottom cover) is a fire risk: don't charge, puncture or bend it. Recycle it properly.
> - **Analogy:** a desktop is a house with rooms you can rearrange. A laptop is a caravan: everything is custom-fitted, so check the exact part number before ordering.

Look inside the PC on your bench:

```bash
bench
bench inspect
bench manual
```

**What you should see:** job card **T1** and the PC **PC-1**: its PSU, motherboard, CPU and cooler, two RAM sticks in **A2** and **B2**, and an NVMe SSD in **M2_1** marked `[Windows, user files]`.

Look carefully at the RAM lines. **Don't touch anything yet.** A professional reads the ticket first.

---

## Part B · The methodology

![The six steps](img/lab01-methodology.svg)

> **Know-how card: the CompTIA troubleshooting methodology**
> - **What it is:** six steps, always in this order:
>   1. **Identify the problem.** Gather information, question the user, find out what changed, reproduce the problem, **back up data first**.
>   2. **Establish a theory of probable cause.** Question the obvious; start with the simplest cause.
>   3. **Test the theory to determine the cause.** If it's not confirmed, form a new theory or escalate.
>   4. **Establish a plan of action and implement the solution.** Follow vendor instructions and company policy.
>   5. **Verify full system functionality** and, if applicable, put preventive measures in place.
>   6. **Document findings, actions and outcomes.**
> - **When you use it:** on every ticket. Exam questions often ask "what should the technician do NEXT?", and the answer is the next step in this list.
> - **Analogy:** a good doctor listens, suspects, tests, treats, checks the recovery, and writes the notes. A bad mechanic swaps parts until something works.

---

## Part C · Work the job card

```bash
bench ticket T1
```

Now work through the six steps. For each step, **do it on the bench and record it** with `bench step N "..."`. One example run:

| Step | What you do on the bench | Record it |
|---|---|---|
| 1 | Read the ticket. Power it on to reproduce the problem: `bench power`. What did the user say changed? | `bench step 1 "Beeps repeatedly and no picture since the office move. Reproduced: long repeating beeps, DRAM LED lit."` |
| 2 | What does that beep pattern point to? (`bench manual` lists them.) What could a move have done? | `bench step 2 "..."` |
| 3 | Test your theory without spending money: `bench inspect` | `bench step 3 "..."` |
| 4 | Fix it: `bench reseat ram:...` | `bench step 4 "..."` |
| 5 | Verify: `bench power`. Does Windows start? | `bench step 5 "..."` |
| 6 | Document and close | `bench step 6 "..."` then `bench close T1 "..."` |

> ⚠️ `bench close` refuses until you've powered the PC on **after** your last change. That's step 5, enforced.

**What you should see at the end:** `bench tickets` shows `[T1] CLOSED`, and the fix cost GHS 0.

---

## Part D · A real computer: your codespace

The bench PCs are simulated, but your codespace is a real computer. Or is it?

```bash
lscpu | head -20          # processor: model, cores, threads
free -h                   # memory: total, used, available
lsblk                     # storage devices and partitions
df -h /                   # free space on the main file system
lscpu | grep -i hypervisor
```

**What you should see:** a few CPU cores, a few GB of RAM, and most likely a line saying `Hypervisor vendor: Microsoft`. Your "computer" is a **virtual machine** in a Microsoft Azure data centre, and inside that VM your codespace runs in a **container**.

> **Know-how card: virtualization (preview of Core 1 domain 4)**
> - **Hypervisor:** software that runs virtual machines. **Type 1** runs directly on the hardware (Hyper-V, VMware ESXi): used in data centres. **Type 2** runs on top of an ordinary OS (VirtualBox, VMware Workstation): used on desktops.
> - **Container:** shares the host's OS kernel. It's lighter and faster to start than a VM, but less isolated.
> - **Analogy:** a VM is a flat in an apartment block: its own front door, kitchen and bathroom. A container is a room in a shared house: its own lock, but a shared kitchen.

---

## Windows corner

| Task | Windows | This lab (Linux) |
|---|---|---|
| CPU, RAM, model | `msinfo32`, Task Manager → Performance | `lscpu`, `free -h` |
| Disks | Disk Management (`diskmgmt.msc`) | `lsblk`, `df -h` |
| Is it a VM? | `systeminfo` (look for "Hyper-V" / "Virtual Machine") | `lscpu | grep -i hypervisor` |

---

## Questions

Write your answers in `my-work/answers/lab01.md`.

**Q1.** Using the analogies table, explain the difference between RAM and storage. What happens to each when the power goes off?

**Q2.** In Part C, what was the cause, and which step of the methodology proved it?

**Q3.** Why does step 1 include "back up data" before you change anything?

**Q4.** A user says their PC "stopped working after the update last night". Which methodology step does the phrase "what changed?" belong to, and what would you ask next?

**Q5.** In step 3 your theory turns out to be wrong. What are your two options?

**Q6.** From Part D: how many CPU cores and how much RAM does your codespace have? Is it a physical or a virtual machine? How do you know?

**Q7.** Explain the difference between a Type 1 and a Type 2 hypervisor, with one example of each.

**Q8.** Using the laptop exploded view: a user wants a bigger SSD in their laptop. In what order would you remove the layers, what must you disconnect first, and which two things must you check about the new M.2 SSD before buying it?

---

## Key terms

| Term | Meaning |
|---|---|
| POST | Power-On Self-Test: the firmware's checks before the OS loads |
| Beep code / debug LED | How the board reports where POST stopped |
| DIMM | A desktop RAM module (laptops use the smaller SO-DIMM) |
| Escalate | Pass a problem to a more senior technician or the vendor |
| Hypervisor | Software that creates and runs virtual machines |
| Exploded view | A drawing with parts pulled apart along the lines where they fit together |
| FRU | Field-Replaceable Unit: a part a technician can swap on site |

## Finish

```bash
labctl check 1
labctl submit 1
```
