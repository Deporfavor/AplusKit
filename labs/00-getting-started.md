# 00 · Getting started with the A+ Lab Kit

This course prepares you for **CompTIA A+**: Core 1 (220-1201) and Core 2 (220-1202). Every lab runs **in your web browser**, so you don't need to install anything and any laptop will do.

![How the lab works](img/how-the-lab-works.svg)

> **Analogy: a flight simulator for technicians.** Pilots train in simulators before they touch a real plane. Here, the **repair bench** simulates PCs that you can open, test, fix and build. They follow the real rules, so a PC with no RAM really won't POST. Everything that is *software* (disks, file systems, users, permissions, networks, malware, backups) is **real**: you do it on a real Linux system inside your codespace.

| Tool | What it is | Labs |
|---|---|---|
| `bench` | The virtual repair bench: job cards, PCs, a parts catalogue, test equipment, BIOS | 1-5 |
| `disklab` | Real virtual disks you partition, format and mount | 4 |
| `net` | A real small-office network: router, DHCP, DNS, NAT, servers | 6, 10 |
| `sudo`, `ps`, `chmod`... | A real Linux "customer PC" with users, files and processes | 7-10 |
| `pcsec` | The customer PC's security console (anti-malware, System Restore) | 8, 10 |

> **About Windows.** About half of Core 2 is about Windows tools (Task Manager, `sfc`, `chkdsk`, Group Policy...). A codespace is Linux, so each lab maps the Linux command you use to its Windows equivalent, and [`docs/windows-linux-cheatsheet.md`](../docs/windows-linux-cheatsheet.md) lists them all. Practise the Windows side on your own PC too.

---

## 1. One-time setup (about 20 minutes)

### 1.1 Get a GitHub account
Sign up free at [github.com](https://github.com). A free account includes Codespaces hours every month, which is enough for this course if you **stop your codespace when you finish** (section 4). Students can also apply for the **GitHub Student Developer Pack** (education.github.com), which raises the allowance.

### 1.2 Make your own copy of the lab kit
1. Open the template: **github.com/Deporfavor/AplusKit**
2. Click **Use this template**, then **Create a new repository**.
   - ⚠️ Not "Open in a codespace". That gives you a codespace with nowhere to save your work.
3. **Owner:** you. **Name:** `aplus-labs-yourname`. The name **must contain `aplus`**.
4. Choose **Private**, then click **Create repository**.

### 1.3 Let your lecturer see your work
In your repository: **Settings → Collaborators → Add people → `Deporfavor`**.

### 1.4 Open your codespace
In **your** repository: **Code → Codespaces → Create codespace on main**. The first build takes about 5 minutes.

### 1.5 Health check (homework before Lab 1)

```bash
labctl doctor
```

You should see green ✔ lines ending in *"All good"*. 📸 Send a screenshot to your lecturer at least 48 hours before Lab 1.

---

## 2. The routine for every lab

```bash
labctl hello 3          # sign the attendance book (first, every time)
labctl start-lab 3      # set the lab up from scratch
# ... follow labs/lab03-....md ...
labctl check 3          # see your score, as often as you like
labctl submit 3         # hand in. You can submit again; the last upload counts
```

Answers to each lab's questions go in **`my-work/answers/labNN.md`**. Some labs also put files in `my-work/labNN/`.

**Mock exams (labs 5 and 10)** have a theory paper you answer in the terminal: `labctl exam 5` / `labctl exam 10`. Type the letter of your answer and it is saved at once; `s` hands it in. The full guide is at the top of each mock exam sheet.

---

## 3. Using the repair bench

```bash
bench                     # the job cards and the PC on your bench
bench ticket T1           # read a job card
bench power               # press the power button: watch and listen
bench inspect             # open the side panel and look
bench test psu            # use a tool: outlet | psu | cmos | ram | disk | temps | monitor
bench parts ram           # the parts catalogue, with prices
bench help                # every command
```

**Every command is logged**, and the marker reads the log. Work like a professional:
- **Test before you replace.** Swapping good parts costs the customer money, and the marker notices.
- **Record the six troubleshooting steps** on the job card: `bench step 1 "..."` up to `bench step 6 "..."`.
- **Verify, then close.** Power the PC on after your fix (and run `bench stress` for heat or power problems), then `bench close T1 "what was wrong and what you did"`.

---

## 4. Saving, stopping and coming back

- Your bench work is saved automatically in `my-work/bench/`.
- **Stop your codespace when you finish**: github.com → your photo → **Your codespaces** → **⋯** → **Stop codespace**. Codespaces also stop after 30 idle minutes.
- When you come back, the lab is brought back automatically (or run `labctl resume`).
- **Never delete your codespace** before `labctl submit`.
- `labctl start-lab N` always resets that lab, **including its repair bench**. To continue where you were, don't start it again: just carry on, or use `labctl resume`.

---

## 5. Troubleshooting

| Symptom | Fix |
|---|---|
| `labctl: command not found` | `bash .devcontainer/post-create.sh`, then open a new terminal |
| doctor: *"inside the TEMPLATE"* | Do step 1.2 again and open the codespace from **your** repository |
| doctor: *"Repo name must contain aplus"* | Rename the repository (Settings → General) |
| `bench: there is no repair bench` | Start the lab: `labctl start-lab N` |
| `net: no lab is running` | `labctl resume` |
| `submit`: *"git-lfs: command not found"* | `rm -f .git/hooks/pre-push .git/hooks/post-checkout .git/hooks/post-commit .git/hooks/post-merge` |
| You broke everything | `labctl start-lab N` gives you a clean start |
