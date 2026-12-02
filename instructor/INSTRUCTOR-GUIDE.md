# Instructor guide: A+ Lab Kit

The A+ kit uses the same system as your CCNA and DBA kits: a public template repo, one codespace per student, `labctl` for attendance, setup, auto-marking and submission, and `roster.py` for the class view. The CCNA network engine (FRRouting + namespaces) is reused unchanged for labs 6 and 10.

> **Analogy:** each codespace is a training workshop that rearranges itself for each lesson. Lab 3 is a repair bench with four broken PCs, lab 8 is an infected laptop, lab 9 is a Finance office on a Thursday morning.

## 1. What's in the kit

```text
.devcontainer/      Ubuntu 24.04 + FRR + disk tools (parted, mkfs.*, ntfs-3g) + cron (privileged)
scripts/
  labctl.sh         doctor, hello, start-lab, resume, check, submit, update
  labsetup.py       builds/clears each lab: bench, disks, network, users, malware, backups
  bench.py          the repair-bench simulator (power, POST, BIOS, tests, parts, RAID, job cards)
  parts.json        parts catalogue with fictional GHS prices: edit freely
  disklab.py        loop-device "disks" with safe /dev/lab/... names
  pcsec.py          customer-PC security console (isolate, System Restore, AV defs/scan/quarantine)
  pcday.py          the backup lab's Monday-to-Thursday calendar
  netlab.py, swsh.py, net.sh, udhcpc.script, portsim.py    network engine (labs 6, 10)
  checks.py         auto-marker -> my-work/evidence/labNN_<user>.txt (SCORE x/10)
scenarios/labNN.json  what each lab sets up (bench PCs and faults, disks, malware...)
topologies/lab06, lab10.json   the office networks
labs/               getting started + 10 sheets, img/ (18 diagrams), answers/, files/
docs/               Windows <-> Linux cheat sheet
```

**Answer keys** are in your private Claude Docs page, not in this repo.

## 2. Publish the template

As for the CCNA kit:

1. Create a public repo **`aplus-lab-kit`** (tick *Add a README*).
2. Open a codespace on it, drag in `aplus-lab-kit.zip`, then run:
   ```bash
   unzip -o aplus-lab-kit.zip -d /tmp/kit && bash /tmp/kit/install.sh
   ```
3. In the repo's Settings, tick **Template repository**. Then run **Codespaces: Rebuild Container** and `labctl doctor`.

## 3. Dry run (please do this before the students)

The bench simulator, the parts rules and the marker were tested here against simulated sessions: every bench lab reaches 10/10 with the model solution. The **real-Linux parts** (loop-device disks, cron-based malware, users, tar backups) could not run where the kit was built. These are the items to test first:

| # | Test | Pass looks like |
|---|---|---|
| 1 | `labctl doctor` | ✔ *Virtual disks work* and ✔ *Virtual cables work* |
| 2 | Lab 4 Part A, disk 1 | `lsblk -f /dev/lab/disk1` shows ext4 DATA + exfat SHARE |
| 3 | Lab 8 step 4b | svc-update comes back within about 60 s after `pkill` (cron is running) |
| 4 | Lab 9 Part D | `sha256sum -c` all OK, and `draft-old.txt` stays deleted |
| 5 | Lab 6 Part B | APIPA first, then a lease after fixing the pool |

Use `labctl check N` in the template, **never `labctl submit`** (that would push your test work to every student). If something misbehaves, send me the evidence file, `/tmp/aplus-resume.log` or the error, and I'll patch it.

**Known risk:** some container hosts don't create partition device nodes for loop disks. `disklab refresh` creates them with `mknod`. If lab 4 Part A still fails on your dry run, tell me the output of `disklab list` and `ls -l /dev/loop*`.

## 4. Marking

| Part | Where | How |
|---|---|---|
| Practical | `my-work/evidence/labNN_<user>.txt` | Automatic: bench job cards, disks, users, files, processes, network tests |
| Working | same file | Bench command log, purchases, job-card steps, security-console events with timestamps |
| Written answers | `my-work/answers/labNN.md` | By hand against the private key (1-2 auto-marks for having answered) |
| Exams (labs 5, 10) | Section A: `my-work/exam/aplus-lab05_<user>.json` / `aplus-lab10_<user>.json` | `instructor/mark_exams.py` with your private key, 20 marks |

The bench log is the best cheating detector: students with identical command sequences, timestamps or resolution text stand out.

### Theory exams (`labctl exam 5 / labctl exam 10`)

Each mock exam has 20 scenario multiple-choice questions that students answer **inside the codespace** with `labctl exam 5 / labctl exam 10`.
Every keypress is saved, so a dropped connection loses nothing. The options are shuffled per student (stored in your order),
and after `SUBMIT` the answers are locked and stamped.

**The answer keys are not in this repository**, because students can read it. You have them separately:
`aplus-lab05.key.json, aplus-lab10.key.json` (in `exam-keys.zip`) plus a private answer-key doc with explanations.
Put the key files in `~/exam-keys/` on the machine you mark from, **never** in the template.

Mark the whole class at once:

```bash
python3 instructor/mark_exams.py aplus-lab05 --detail     # reads every student repo (uses the roster token)
python3 instructor/mark_exams.py aplus-lab10 --all
```

You get each student's score out of 20, time used and submission time, plus warnings: *NOT SUBMITTED*, *EDITED AFTER SUBMIT*
(the integrity stamp no longer matches) and *over time*. You also get a question analysis (% correct and the most common wrong
answer per question), which shows you what to re-teach, and a CSV in your home folder.

*Letting a student redo an exam:* delete their `my-work/exam/<exam>_<user>.json` (or set `"submitted_at": null` in it) and
ask them to run the command again.

## 5. Running an online session (2-2.5 h)

| Time | What happens |
|---|---|
| 0:00 | `labctl hello N` + `labctl start-lab N`; you run `python3 instructor/roster.py --watch 120` |
| 0:05 | 10-15 min on the lab's know-how cards and diagrams |
| 0:20 | Students work in breakout rooms with lab captains. In bench labs, ask captains to make their team *say the theory before testing it* |
| 1:20 | Regroup: one student demonstrates a ticket live, others compare costs (`bench cost`) |
| 1:45 | `labctl check` → `labctl submit`; `roster.py --lab N` lists who hasn't submitted |

## 6. Roster

Same as the CCNA kit, but the token is stored separately and student repos must contain **`aplus`**:

```bash
python3 instructor/roster.py --setup       # once
python3 instructor/roster.py --watch 120
python3 instructor/roster.py --lab 5
```

## 7. Things worth knowing

- **Windows coverage.** About half of Core 2 is Windows-specific. Each lab has a "Windows corner", and `docs/windows-linux-cheatsheet.md` maps every tool. Lab 16 (planned) needs real Windows: students' own PCs, or a Windows VM if your institution has Azure Dev Tools for Teaching.
- **Editing the bench.** Prices and parts live in `scripts/parts.json`. Scenarios (PCs and faults) are in `scenarios/labNN.json`. Fault types the marker understands: `ram_unseated`, `ram_bad`, `psu_dead`, `display_on_board`, `dust`, `paste_dry`, `cmos_low`, `front_panel`, `cpu_fan`, `gpu_power`, `disk_failing`, `raid_degraded`, `raid_new`. Ask me if you want new ones (for example a swollen laptop battery).
- **Lab 8 is safe.** The "malware" is a bash loop that writes to a log in `/tmp`, tries to reach a documentation-only address (203.0.113.66) and burns some CPU. It lives in a sandbox user (`efua`) and is removed by the next `labctl start-lab`.
- **`labctl start-lab N` resets that lab**, including the bench. Tell students to use `labctl resume`, or just carry on, when they come back to unfinished work.
