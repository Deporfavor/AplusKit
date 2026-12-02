# Lab 9 · Backups, recovery and operational procedures

| | |
|---|---|
| **CompTIA A+ objectives** | Core 2 4.3 backup and recovery (full, incremental, differential, synthetic; 3-2-1; GFS; testing restores) · 4.1 ticketing and documentation · 4.2 change management · 4.4-4.6 safety, environment and professionalism |
| **Time** | 2.5 hours |
| **You will be able to** | run full and incremental backups, restore to a point in time and prove it's exact, keep an off-site copy, and complete an incident ticket and a change request |

```bash
labctl hello 9
labctl start-lab 9
pcday
```

The Finance office keeps its files in **`/srv/finance`**. You'll live through four days: Monday to Thursday. At the end of each day you take a backup. On Thursday morning, disaster.

---

## Part A · Backup types

![Backup types](img/lab09-backup-types.svg)

> **Know-how card: backup types**
> - **Full:** everything, every time. Simplest restore, slowest backup, most space.
> - **Incremental:** only what changed since the **last backup of any kind**. Fastest backup; the restore needs the full + **every** incremental, in order.
> - **Differential:** what changed since the **last full**. It grows each day; the restore needs the full + the **latest** differential only.
> - **Synthetic full:** a new full built on the backup server from the old full + incrementals, without reading the PC again.
> - **Analogy:** photographing a whiteboard. Full = the whole board every evening. Incremental = only what was added since yesterday's photo. Differential = everything added since Monday's photo.

![3-2-1](img/lab09-321.svg)

---

## Part B · Monday: full backup

```bash
sudo tree /srv/finance 2>/dev/null || sudo find /srv/finance -type f
sudo mkdir -p /backup
sudo tar --listed-incremental=/backup/finance.snar -czf /backup/finance-1-mon-full.tar.gz -C /srv finance
ls -lh /backup
```

> `--listed-incremental` keeps a **snapshot file** (`finance.snar`) recording what has been backed up. The first run with a new snapshot file is a **full (level 0)** backup. Each later run with the **same** file backs up only what changed: an **incremental**.

---

## Part C · Tuesday and Wednesday: incrementals

```bash
pcday next          # Tuesday: staff change some files during the day
sudo tar --listed-incremental=/backup/finance.snar -czf /backup/finance-2-tue-inc.tar.gz -C /srv finance
pcday next          # Wednesday
sudo tar --listed-incremental=/backup/finance.snar -czf /backup/finance-3-wed-inc.tar.gz -C /srv finance
ls -lh /backup
tar -tzf /backup/finance-2-tue-inc.tar.gz
```

**What you should see:** the incrementals are **much smaller** than Monday's full backup, and they list only the files that changed (plus the folder entries tar needs to track deletions).

**Off-site copy (the "1" in 3-2-1):**

```bash
sudo mkdir -p /backup-offsite
sudo cp /backup/*.tar.gz /backup-offsite/
```

In real life the off-site copy is in another building or in the cloud, and ideally offline or immutable, so ransomware can't reach it.

---

## Part D · Thursday: disaster and restore

```bash
pcday next
sudo ls -R /srv/finance
sudo head -c 100 /srv/finance/budget/budget-2026.csv
```

**What you should see:** the `payroll` folder is gone and the budget file is garbage.

> **Methodology reminder:** step 1 says *back up before you change anything*. Even a broken folder may hold evidence. Keep a copy of the damaged state first.

```bash
sudo mv /srv/finance /srv/finance-damaged-thursday
```

Restore: the full backup first, then **each incremental in order**. Using `/dev/null` as the snapshot file tells tar to *apply* the incrementals, including the deletions they recorded:

```bash
for f in /backup/finance-1-mon-full.tar.gz /backup/finance-2-tue-inc.tar.gz /backup/finance-3-wed-inc.tar.gz; do
  sudo tar --listed-incremental=/dev/null -xzf "$f" -C /srv
done
```

**Prove it.** A backup you haven't tested is only a hope:

```bash
cd /srv && sudo sha256sum -c /var/lib/aplus/backup/manifest-wed.sha256 ; cd ~
sudo ls /srv/finance/reports           # draft-old.txt was deleted on Wednesday: it must NOT come back
```

**What you should see:** every line ends in `OK`, and `draft-old.txt` is absent.

---

## Part E · Paperwork: the ticket and the change request

> **Know-how card: documentation**
> - **Tickets** record every incident: who, what, when, severity, the steps taken, the root cause, the fix, the time. They feed the **knowledge base** and prove what was done.
> - **Change management:** any planned change (like a new nightly off-site backup) goes through a **request**: purpose, scope, risk analysis, a **rollback plan**, testing in a sandbox, user acceptance and **CAB** (Change Advisory Board) approval.
> - **Analogy:** a hospital's patient notes (tickets) and its surgery consent form (change request). Nobody operates without the form.

Fill in both files completely:

- `my-work/lab09/ticket.md`: Thursday's incident
- `my-work/lab09/change-request.md`: a proposal to automate nightly backups with a weekly off-site copy

---

## Know-how card: safety and the environment (exam favourites)

| Topic | Remember |
|---|---|
| ESD | Wear an anti-static wrist strap; hold parts by the edges; use anti-static bags |
| Lifting | Bend your knees, not your back; get help above roughly 23 kg |
| Fire | Electrical fire = Class C (US) / Class E: CO₂ extinguisher, never water |
| Batteries, toner, CRTs | Hazardous waste: recycle per local rules; check the **SDS** (Safety Data Sheet) |
| Power | UPS for clean shutdowns; surge protector against spikes |
| Data handling | Licensing, PII, chain of custody for evidence |

---

## Questions

Write your answers in `my-work/answers/lab09.md`.

**Q1.** Compare the sizes of your three backup files. Why is the full backup so much bigger?

**Q2.** If the Wednesday incremental had been lost, what state could you restore to? What if Monday's full had been lost?

**Q3.** With **differential** backups instead, which files would Thursday's restore have needed?

**Q4.** Explain the 3-2-1 rule using what you built in this lab. What part of it is still missing?

**Q5.** Why does restoring with `--listed-incremental=/dev/null` make `draft-old.txt` disappear?

**Q6.** What is a rollback plan, and why must every change request have one?

**Q7.** What is GFS (grandfather-father-son) rotation?

---

## Key terms

| Term | Meaning |
|---|---|
| RPO / RTO | Recovery Point Objective (how much data you can lose) / Recovery Time Objective (how long you can be down) |
| Snapshot file (`.snar`) | tar's record of what has been backed up, used for incrementals |
| Off-site / offline / immutable | Away from the building / disconnected / can't be changed: protects against ransomware |
| CAB | Change Advisory Board: approves changes |
| SDS | Safety Data Sheet: how to handle and dispose of a material |

## Finish

```bash
labctl check 9
labctl submit 9
```
