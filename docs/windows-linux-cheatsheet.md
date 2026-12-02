# Windows ↔ Linux command cheat sheet for A+

The labs run on Linux. The A+ exam expects you to know the **Windows** tools too. Learn both columns.

## Command line

| Task | Windows (cmd / PowerShell) | Linux |
|---|---|---|
| List files | `dir` / `Get-ChildItem` | `ls -la` |
| Change folder / where am I | `cd` / `cd` with no argument | `cd` / `pwd` |
| Make / remove folder | `md`, `rd` | `mkdir`, `rmdir` (`rm -r`) |
| Copy, move, delete | `copy`, `xcopy`, `robocopy`, `move`, `del` | `cp`, `rsync`, `mv`, `rm` |
| Show a file | `type` | `cat`, `less` |
| Search inside files | `findstr` | `grep` |
| Help for a command | `command /?` | `man command`, `command --help` |
| Who am I / computer name | `whoami`, `hostname` | `whoami`, `hostname` |
| Users and groups | `net user`, `net localgroup` | `useradd`, `usermod -aG`, `id`, `passwd` |
| File permissions | `icacls` | `chmod`, `chown` |
| Run as administrator | "Run as administrator", `runas` | `sudo` |
| Processes | `tasklist`, `taskkill /PID n /F`, Task Manager | `ps aux`, `top`, `kill`, `kill -9` |
| Services | `net start/stop`, `services.msc` | `systemctl start/stop` |
| Install software | `winget install` | `apt install` |
| Disks | `diskpart`, `diskmgmt.msc`, `format` | `lsblk`, `parted`, `mkfs`, `mount` |
| Check / repair file system | `chkdsk /f /r` | `fsck` |
| Repair system files | `sfc /scannow`, `DISM /Online /Cleanup-Image /RestoreHealth` | reinstall packages |
| Group Policy | `gpupdate /force`, `gpresult /r` | - |
| Shut down / restart | `shutdown /s /t 0`, `shutdown /r` | `shutdown now`, `reboot` |
| System information | `systeminfo`, `msinfo32`, `winver` | `uname -a`, `lscpu`, `free -h` |

## Networking

| Task | Windows | Linux |
|---|---|---|
| IP settings | `ipconfig`, `ipconfig /all` | `ip addr`, `ip route`, `cat /etc/resolv.conf` |
| Renew DHCP | `ipconfig /release`, `ipconfig /renew` | `dhclient` / (lab: `net PC1 dhcp`) |
| Flush DNS cache | `ipconfig /flushdns` | `resolvectl flush-caches` |
| Test reachability | `ping`, `tracert`, `pathping` | `ping`, `traceroute` |
| Name lookup | `nslookup` | `nslookup`, `dig` |
| Connections / ports | `netstat -an` | `ss -tan` |
| Test a port | `Test-NetConnection host -Port 25` | `nc -zv host 25` |
| Map a share | `net use Z: \\server\share` | `mount -t cifs //server/share /mnt` |

## Management consoles (Windows only: know them for the exam)

| Console | Opens |
|---|---|
| `devmgmt.msc` | Device Manager |
| `diskmgmt.msc` | Disk Management |
| `eventvwr.msc` | Event Viewer |
| `services.msc` | Services |
| `taskschd.msc` | Task Scheduler |
| `compmgmt.msc` | Computer Management |
| `lusrmgr.msc` | Local Users and Groups |
| `gpedit.msc` | Local Group Policy Editor |
| `perfmon.msc` | Performance Monitor |
| `certmgr.msc` | Certificates |
| `msconfig` | System Configuration |
| `regedit` | Registry Editor |
| `resmon` | Resource Monitor |
