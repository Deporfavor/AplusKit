# Lab 5 · Mock exam 1 (covers Labs 1-4)

| | |
|---|---|
| **CompTIA A+ objectives** | Core 1 3.x hardware, 5.1 methodology, 5.2 and 5.3 troubleshooting · Core 2 1.x file systems |
| **Time** | 2 hours: **Section A** theory (45 min) + **Section B** practical (75 min) |
| **Marks** | Section A: 20 (answer with `labctl exam 5`) · Section B: 10 (`labctl check 5`) |
| **Rules** | Closed book. You may use `bench help` and `bench manual`. |

```bash
labctl hello 5
labctl start-lab 5
labctl exam 5            # Section A (theory)
```

Section A is answered with `labctl exam 5`. Section B notes go in `my-work/answers/lab05.md`.

---

## Section A · Theory (20 marks, 1 mark each, 45 minutes)

20 scenario questions, all multiple choice. You answer them **inside the codespace**, one question at a time:

```bash
labctl exam 5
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
| take a break / leave | `q` saves everything. Run `labctl exam 5` again to carry on |

- **Nothing is lost.** Every answer is saved the moment you type it, even if the codespace disconnects.
- **No marks are taken off** for wrong answers, so answer every question. The review screen shows any you skipped.
- **Your options are shuffled.** Your neighbour's "B" isn't your "B", so don't compare.
- After `SUBMIT` your answers are uploaded and locked. `labctl exam 5 --receipt` shows what you handed in.
- Your lecturer has the answer key; it's not in this kit.

Then do Section B in the same codespace (`labctl start-lab 5` if you haven't yet).

---

## Section B · Practical: three job cards (10 marks)

```bash
bench
bench tickets
```

| Card | PC | Marks |
|---|---|---|
| E1 | PC-1 | 2: fixed and verified |
| E2 | PC-2 | 3: fixed and verified |
| E3 | PC-3 | 3: fixed and verified (it must pass `bench stress`) |
| All | | 1: every card closed with a clear resolution |
| All | | 1: no good parts replaced |

Diagnose before you replace. Every command is logged and the evidence file shows your working. In `my-work/answers/lab05.md`, under **Practical notes**, write one line per card: *cause / how you proved it / fix*.

```bash
labctl check 5      # as often as you like
labctl submit 5     # before the time is up
```
