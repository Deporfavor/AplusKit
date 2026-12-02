# Lab 10 · Mock exam 2 (covers Labs 6-9)

| | |
|---|---|
| **CompTIA A+ objectives** | Core 1 2.x, 5.5 · Core 2 1.x, 2.x, 3.x, 4.x |
| **Time** | 2 hours: **Section A** theory (45 min) + **Section B** practical (75 min) |
| **Marks** | Section A: 20 (answer with `labctl exam 10`) · Section B: 10 (`labctl check 10`) |
| **Rules** | Closed book. You may use `--help`, `man` and `pcsec help`. |

```bash
labctl hello 10
labctl start-lab 10
labctl exam 10            # Section A (theory)
```

Section A is answered with `labctl exam 10`. Section B notes go in `my-work/answers/lab10.md`.

---

## Section A · Theory (20 marks, 1 mark each, 45 minutes)

20 scenario questions, all multiple choice. You answer them **inside the codespace**, one question at a time:

```bash
labctl exam 10
```

![What the exam screen looks like](img/exam-screen.svg)

| To... | Type |
|---|---|
| answer | `a`, `b`, `c` or `d`, then Enter. It is saved at once and the next question appears |
| move | Enter = next · `p` = previous · a number (e.g. `12`) = go to that question |
| change an answer | go back to the question and type another letter (`x` clears it) |
| mark a question to come back to | `f` (flag) |
| see all your answers | `r` (review) |
| hand in | `s`, then type `SUBMIT` |
| take a break / leave | `q` saves everything. Run `labctl exam 10` again to carry on |

- **Nothing is lost.** Every answer is saved the moment you type it, even if the codespace disconnects.
- **No marks are taken off** for wrong answers, so answer every question. The review screen shows any you skipped.
- **Your options are shuffled.** Your neighbour's "B" isn't your "B", so don't compare.
- After `SUBMIT` your answers are uploaded and locked. `labctl exam 10 --receipt` shows what you handed in.
- Your lecturer has the answer key; it's not in this kit.

Then do Section B in the same codespace (`labctl start-lab 10` if you haven't yet).

---

## Section B · Practical: the Friday-afternoon office (10 marks)

![Lab 10 network](img/lab10-topology.svg)

Five problems are waiting. Each is worth 2 marks. Diagnose before you change anything.

| # | Ticket |
|---|---|
| 1 | *"PC1 says No network access."* The router's DHCP settings are in `my-work/lab10/dnsmasq.conf`. After any change: `net R1 dhcp-server my-work/lab10/dnsmasq.conf`, then `net PC1 dhcp`. |
| 2 | *"This server's fan has been at full speed since yesterday."* Something is using the CPU and keeps coming back. Remove it completely. (`pcsec` is available.) |
| 3 | *"Ama in Finance deleted `payroll/payroll-2026-11.csv` this morning."* Backups are in `/backup` (Mon full, Tue and Wed incrementals). Restore **that file only**, exactly as it was on Wednesday evening, without touching anything else in `/srv/finance`. |
| 4 | *"Anyone can open the HR folder!"* `/srv/shared/hr` must be readable and writable by the **hr** group only, and nobody else may read anything in it. |
| 5 | *"Abena from HR can't open the HR folder."* Abena needs access; the user `intern` must still have none. |

In `my-work/answers/lab10.md`, under **Practical notes**, write one line per ticket: *cause / how you proved it / fix*.

```bash
labctl check 10     # as often as you like
labctl submit 10    # before the time is up
```
