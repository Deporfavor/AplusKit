# Lab 7 · Operating systems and the command line

| | |
|---|---|
| **CompTIA A+ objectives** | Core 2 1.x Linux features and commands (ls, pwd, cd, grep, chmod, chown, sudo, apt, ps, top, kill...) · file permissions and user/group management · Windows command-line tools (mapping) · Core 2 4.8 scripting basics |
| **Time** | 2.5 hours |
| **You will be able to** | work on files from the command line, search logs, create users and groups, set shared-folder permissions, stop a runaway process, install software, and write a small script |

```bash
labctl hello 7
labctl start-lab 7
```

Everything in this lab is **real**. You are the administrator (`sudo`) of a Linux machine, and the Accounts department needs your help.

---

## Part A · Finding your way and reading logs

> **Know-how card: the command line**
> - **What it is:** typing instructions instead of clicking. It's slower to learn but much faster to use, it can be scripted and repeated, and it works over a remote connection.
> - **Analogy:** clicking is pointing at items on a menu. The command line is telling the chef exactly what you want, in one sentence.

```bash
pwd                         # where am I?
ls -la /var/log/aplus       # list, including hidden files and details
cd /var/log/aplus ; ls
wc -l app.log               # how many lines?
head -5 app.log ; tail -5 app.log
grep ERROR app.log | head
grep -c ERROR app.log                   # count ERROR lines
grep -c "disk full" app.log
grep ERROR app.log | sort | uniq -c | sort -rn | head    # which errors happen most?
cd ~
```

Write the counts in your answers (Q1).

---

## Part B · Users and groups

> **Know-how card: accounts**
> - **What they are:** each person gets their own **user account**. **Groups** collect users who need the same access, so you give rights to the group, not to each person.
> - **Principle of least privilege:** give people the minimum access they need, nothing more.
> - **Analogy:** staff ID cards (users) and door-access levels (groups). You don't programme every door for every person; you put them in "Accounts staff".

Two new Accounts staff start today, **amina** and **yaw**:

```bash
sudo useradd -m -s /bin/bash amina
sudo useradd -m -s /bin/bash yaw
echo 'amina:Welcome!2026' | sudo chpasswd
echo 'yaw:Welcome!2026'   | sudo chpasswd
sudo groupadd accounts
sudo usermod -aG accounts amina
sudo usermod -aG accounts yaw
id amina
getent group accounts
```

> In real life, force a password change at first login (`sudo passwd -e amina`) and never reuse a "Welcome" password.

---

## Part C · A shared folder with the right permissions

![Permissions](img/lab07-permissions.svg)

The Accounts team needs `/srv/accounts`: they can read and write, nobody else can even look inside, and new files automatically belong to the team.

```bash
sudo mkdir /srv/accounts
sudo chown root:accounts /srv/accounts
sudo chmod 2770 /srv/accounts
ls -ld /srv/accounts
```

**What you should see:** `drwxrws--- ... root accounts ... /srv/accounts`

Test it as each person (`sudo -u NAME` runs a command as that user):

```bash
sudo -u amina touch /srv/accounts/budget.xlsx      # works
sudo -u yaw ls -l /srv/accounts                    # works: group is 'accounts' thanks to setgid
sudo -u intern ls /srv/accounts                    # Permission denied, as it should be
```

---

## Part D · A runaway process

Users say the machine has been slow since this morning.

```bash
top                                 # press q to quit. Which process uses ~100% CPU, and as which user?
ps aux --sort=-%cpu | head -5
```

> **Know-how card: processes**
> - **What it is:** every running program is a process with a **PID** (process ID) and an owner.
> - **How:** find it (`top`, `ps`), stop it politely (`kill PID`, which sends SIGTERM), and only if that fails force it (`kill -9 PID`). Then find out **why** it ran away.
> - **Windows:** Task Manager → Details, or `tasklist` / `taskkill /PID 1234 /F`.

Stop it, then check it's gone:

```bash
sudo kill <PID>
ps aux | grep report-gen
```

---

## Part E · Installing software

```bash
sudo apt update
sudo apt install -y tree
tree -L 2 /srv
```

> **Know-how card: package managers**
> - **What they are:** an app store for the command line. They download software from trusted repositories, check signatures, and install its dependencies too.
> - Linux: `apt` (Ubuntu/Debian), `dnf` (Red Hat). Windows: `winget`. macOS: Homebrew (`brew`).

---

## Part F · Your first script

Help-desk staff keep asking users for the same three facts. Automate it. Open **`my-work/lab07/sysinfo.sh`**, complete it, then:

```bash
chmod +x my-work/lab07/sysinfo.sh
./my-work/lab07/sysinfo.sh
```

**What you should see:** exactly three lines: `Hostname: ...`, `IPv4: ...`, `Disk free: ...`.

> **Know-how card: scripts**
> - **What they are:** a file of commands run in order. Use them to automate repetitive tasks, collect information, remap drives, install software or restart services.
> - **File types to recognise for the exam:** `.sh` (Linux shell), `.bat` (Windows batch), `.ps1` (PowerShell), `.vbs` (VBScript), `.js` (JavaScript), `.py` (Python).
> - **Risks:** a script can delete files or change settings by mistake, and a downloaded script can be malware. Read it before you run it.

---

## Windows corner

| Task | Windows (cmd / PowerShell) | Linux |
|---|---|---|
| List files | `dir` | `ls -la` |
| Change folder | `cd` | `cd` |
| Copy / move / delete | `copy`, `move`, `del`, `robocopy` | `cp`, `mv`, `rm`, `rsync` |
| Make folder | `md` | `mkdir` |
| Search text | `findstr` | `grep` |
| Who am I / host name | `whoami`, `hostname` | `whoami`, `hostname` |
| Users | `net user amina /add` | `useradd` |
| Permissions | `icacls` | `chmod`, `chown` |
| Processes | `tasklist`, `taskkill` | `ps`, `top`, `kill` |
| Install software | `winget install` | `apt install` |
| Check system files | `sfc /scannow` | (package verify: `debsums`) |
| Check disk | `chkdsk /f` | `fsck` |
| Apply group policy | `gpupdate /force`, `gpresult` | - |
| Shut down / restart | `shutdown /s /t 0`, `shutdown /r` | `shutdown now`, `reboot` |

---

## Questions

Write your answers in `my-work/answers/lab07.md`.

**Q1.** How many ERROR lines are in `app.log`? How many are "disk full"? Which error happens most? Show the commands you used.

**Q2.** Explain `drwxrws---` part by part, and why `2770` gives that result.

**Q3.** What does the setgid bit (the `s`) do on a shared folder, and why does the Accounts team want it?

**Q4.** Which user was running the runaway process, and what was its PID? Why try `kill` before `kill -9`?

**Q5.** What is the principle of least privilege? Give one example from this lab.

**Q6.** Write the Windows commands that would: add a user `amina`, list running processes, and force-stop the process with PID 4321.

**Q7.** Give two good uses of scripts for a help desk and one risk.

---

## Key terms

| Term | Meaning |
|---|---|
| sudo | Run one command as the administrator (root) |
| PID | Process ID |
| rwx / octal | read 4, write 2, execute 1: owner, group, others |
| setgid on a folder | New files inherit the folder's group |
| Package manager | Installs and updates software from repositories |
| Least privilege | The minimum rights needed to do the job |

## Finish

```bash
labctl check 7
labctl submit 7
```
