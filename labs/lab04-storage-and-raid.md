# Lab 4 · Storage: drives, partitions, file systems and RAID

| | |
|---|---|
| **CompTIA A+ objectives** | Core 1 3.4 storage devices (HDD/SSD, SATA/NVMe/M.2) and RAID 0/1/5/10 · Core 1 5.3 troubleshoot storage and RAID (clicking, SMART, failure to boot, degraded arrays) · Core 2 1.x partitioning (MBR/GPT) and file systems (NTFS, exFAT, FAT32, ext4) |
| **Time** | 2.5 hours |
| **You will be able to** | partition and format real disks, choose the right file system, read SMART data, rebuild a RAID array, build a mirror, and rescue data from a dying drive |

```bash
labctl hello 4
labctl start-lab 4
```

---

## Part A · Partition and format two real disks

> **Know-how card: partitions and file systems**
> - **What they are:** a **partition table** (MBR or GPT) divides a disk into partitions. A **file system** (NTFS, ext4, exFAT...) organises files inside one partition.
> - **Analogy:** the partition table is the plan dividing a plot of land into lots. The file system is how each building inside a lot is laid out (rooms, corridors, a directory at the entrance).

![MBR vs GPT](img/lab04-mbr-gpt.svg)

| File system | Used by | Max file size | Notes |
|---|---|---|---|
| **NTFS** | Windows system and data drives | huge | permissions, encryption, journaling |
| **FAT32** | old USB sticks, EFI system partition | **4 GB** | works everywhere, no permissions |
| **exFAT** | USB sticks and SD cards shared between Windows/macOS | huge | works everywhere, no journaling |
| **ext4** | Linux | huge | permissions, journaling |
| **APFS** | macOS | huge | snapshots, encryption |

Your codespace has two blank virtual disks:

```bash
disklab list
```

> ⚠️ Always use the **`/dev/lab/...`** names. They point only at your lab disks. `/dev/sda`-style names may be the codespace's own drive.

### Disk 1: GPT, two partitions

```bash
sudo parted /dev/lab/disk1 mklabel gpt
sudo parted /dev/lab/disk1 mkpart DATA ext4 1MiB 600MiB
sudo parted /dev/lab/disk1 mkpart SHARE 600MiB 100%
sudo parted /dev/lab/disk1 print
disklab refresh                       # creates /dev/lab/disk1p1 and disk1p2
sudo mkfs.ext4 -L DATA /dev/lab/disk1p1
sudo mkfs.exfat -L SHARE /dev/lab/disk1p2
sudo mount /dev/lab/disk1p1 /mnt/lab/data
echo "Hello from my first file system" | sudo tee /mnt/lab/data/hello.txt
lsblk -f /dev/lab/disk1
df -h /mnt/lab/data
```

**What you should see:** `Partition Table: gpt` with two partitions, then in `lsblk -f`: an `ext4 DATA` partition mounted on `/mnt/lab/data` and an `exfat SHARE` partition.

### Disk 2: you do it

Make **disk2** an **MBR** disk (`mklabel msdos`) with **one** partition using the whole disk, formatted **NTFS** with the label **WINDATA**. Tools: `parted`, `disklab refresh`, `sudo mkfs.ntfs -f -L WINDATA ...`.

---

## Part B · The file server's RAID

![RAID levels](img/lab04-raid.svg)

> **Know-how card: RAID**
> - **What it is:** *Redundant Array of Independent Disks*. Several disks act as one, for speed (striping), safety (mirroring/parity) or both.
> - **When you use it:** servers and NAS boxes, where a single disk failure mustn't stop the business.
> - **Remember:** **RAID is not a backup.** A deleted file or ransomware is "safely" written to every disk at once.

```bash
bench pc NAS-1
bench ticket R1
bench raid status
bench test disk SATA2
```

**What you should see:** `md0: RAID 5 DEGRADED`, with SATA2 `FAILED` and not responding. The data is still available, because RAID 5 survives one failed disk. But one more failure and **everything is lost**. Act now:

```bash
bench replace storage:SATA2 HDD-SATA-2TB
bench raid status                     # the new disk is not in the array yet
bench raid rebuild md0
bench raid status
```

Now the second request on the ticket: a **mirrored volume of at least 4 TB** for backups, using the two new 4 TB disks in SATA4 and SATA5. Which RAID level mirrors two disks? Create it as **md1**:

```bash
bench raid create md1 <level> SATA4 SATA5
bench raid status
bench power
bench close R1 "..."
```

---

## Part C · Rescue a dying drive

```bash
bench pc PC-5
bench ticket R2
bench power
bench test disk SATA1
```

![Inside an HDD and an NVMe SSD](img/anatomy-drives.svg)

> **Know-how card: drive failure signs**
> - **HDD:** clicking or grinding, very slow access, freezes, SMART warnings (*reallocated sectors*, *pending sectors*), "boot device not found".
> - **SSD:** sudden disappearance, read-only mode, SMART *wear level* near 100%.
> - **The rule:** **save the data first**, then replace the drive. Every hour a failing drive runs, it may lose more sectors.

The user's exam papers are on that drive. Plan the rescue:

1. Fit a new drive. Which slot is free? `bench inspect`, `bench parts storage`.
2. Copy everything across: `bench clone SATA1 <new-port>`
3. Make the PC start from the new drive: `bench bios set boot-order ...`
4. Verify (`bench power`, `bench info`), then close.

> **Upgrade bonus:** moving a user from an old HDD to an NVMe SSD makes the PC feel brand new. Mention it to the user.

---

## Windows corner

| Task | Windows | This lab |
|---|---|---|
| Partition and format | Disk Management, `diskpart` | `parted`, `mkfs.*` |
| Initialise as MBR/GPT | Disk Management → Initialize Disk | `parted ... mklabel msdos / gpt` |
| Check a file system | `chkdsk C: /f` | `fsck` |
| Drive letter / mount | assign letter D: | `mount /dev/... /mnt/...` |
| SMART | `wmic diskdrive get status`, vendor tools | `bench test disk` (simulated) |
| Storage Spaces / RAID | Storage Spaces, RAID controller utility | `bench raid` |

---

## Questions

Write your answers in `my-work/answers/lab04.md`.

**Q1.** Give two differences between MBR and GPT. Which does a Windows 11 system disk use, and why?

**Q2.** A user needs a USB stick that works on Windows and a Mac and holds a 6 GB video file. Which file system should it use, and why not FAT32?

**Q3.** Calculate the usable capacity: (a) RAID 0 with 3 × 4 TB, (b) RAID 1 with 2 × 4 TB, (c) RAID 5 with 4 × 2 TB, (d) RAID 10 with 4 × 2 TB.

**Q4.** md0 was degraded but still working. Why was replacing SATA2 urgent anyway?

**Q5.** Explain in one or two sentences why RAID is not a backup.

**Q6.** For PC-5, why did you clone the drive **before** removing it, and why did the PC still start from SATA1 after cloning until you changed something?

**Q7.** Which SMART values told you the drive was failing even though "Overall health" said PASSED?

---

## Key terms

| Term | Meaning |
|---|---|
| NVMe / M.2 | Fast SSD protocol over PCIe / the small card-shaped connector it usually uses |
| SATA | Older storage interface for 2.5"/3.5" drives (about 600 MB/s max) |
| Partition table | MBR (up to 4 primary partitions, 2 TB) or GPT (128 partitions, huge disks) |
| Degraded array | A RAID array still working, but with a failed member |
| SMART | Self-Monitoring, Analysis and Reporting Technology: a drive's health data |
| Hot spare / rebuild | A standby disk / copying data onto a replacement disk |

## Finish

```bash
labctl check 4
labctl submit 4
```
