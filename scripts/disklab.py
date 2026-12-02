#!/usr/bin/env python3
"""disklab - virtual disks for the storage lab.

Analogy: blank drives still in their anti-static bags. Each "disk" is a file
(/var/lib/aplus/disks/NAME.img) attached as a real Linux block device, so parted,
mkfs, mount and lsblk all work on it exactly as on a physical drive.

  disklab list               your lab disks and their device names
  disklab refresh            after partitioning: create /dev/lab/disk1p1 etc.
  disklab create NAME MB     (lab setup) make and attach a blank disk
  disklab attach             (after a restart) re-attach every disk image
  disklab destroy            unmount and remove every lab disk

Always use the /dev/lab/... names. They point only at lab disks, never at the
codespace's own drive.
"""
import glob
import os
import subprocess
import sys

IMG_DIR = "/var/lib/aplus/disks"
LINK_DIR = "/dev/lab"
MNT = "/mnt/lab"


def sh(cmd, check=True):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if check and p.returncode != 0:
        raise SystemExit(f"disklab: {' '.join(cmd)} failed: {p.stderr.strip()}")
    return p.stdout


def ensure_root(argv):
    if os.geteuid() != 0:
        os.execvp("sudo", ["sudo", "-E", sys.executable, os.path.realpath(__file__)] + argv[1:])


def ensure_loop_nodes():
    """Containers often lack /dev/loopN nodes: create them (block major 7)."""
    if not os.path.exists("/dev/loop-control"):
        try:
            os.mknod("/dev/loop-control", 0o660 | 0o020000, os.makedev(10, 237))
        except OSError:
            pass
    for i in range(64):
        p = f"/dev/loop{i}"
        if not os.path.exists(p):
            try:
                os.mknod(p, 0o660 | 0o060000, os.makedev(7, i))
            except OSError:
                pass


def attached():
    """-> {image_path: /dev/loopN}"""
    out = {}
    for line in sh(["losetup", "-l", "-n", "-O", "NAME,BACK-FILE"], check=False).splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[1].strip().startswith(IMG_DIR):
            out[parts[1].strip().replace(" (deleted)", "")] = parts[0]
    return out


def refresh():
    os.makedirs(LINK_DIR, exist_ok=True)
    for f in glob.glob(os.path.join(LINK_DIR, "*")):
        os.remove(f)
    for img, dev in attached().items():
        name = os.path.basename(img)[:-4]
        sh(["partx", "-u", dev], check=False)
        base = os.path.basename(dev)
        os.symlink(dev, os.path.join(LINK_DIR, name))
        for part in sorted(glob.glob(f"/sys/block/{base}/{base}p*")):
            pname = os.path.basename(part)
            node = f"/dev/{pname}"
            if not os.path.exists(node):
                major, minor = open(os.path.join(part, "dev")).read().strip().split(":")
                os.mknod(node, 0o660 | 0o060000, os.makedev(int(major), int(minor)))
            os.symlink(node, os.path.join(LINK_DIR, name + "p" + pname.split("p")[-1]))


def create(name, mb):
    os.makedirs(IMG_DIR, exist_ok=True)
    img = os.path.join(IMG_DIR, f"{name}.img")
    if img in attached():
        sh(["losetup", "-d", attached()[img]], check=False)
    with open(img, "wb") as fh:
        fh.truncate(int(mb) * 1024 * 1024)
    ensure_loop_nodes()
    sh(["losetup", "--find", "--show", "--partscan", img])
    refresh()


def attach():
    ensure_loop_nodes()
    have = attached()
    for img in sorted(glob.glob(os.path.join(IMG_DIR, "*.img"))):
        if img not in have:
            sh(["losetup", "--find", "--show", "--partscan", img], check=False)
    refresh()


def destroy():
    for line in open("/proc/mounts").read().splitlines():
        mp = line.split()[1]
        if mp.startswith(MNT):
            sh(["umount", "-l", mp], check=False)
    for img, dev in attached().items():
        sh(["losetup", "-d", dev], check=False)
    for img in glob.glob(os.path.join(IMG_DIR, "*.img")):
        os.remove(img)
    if os.path.isdir(LINK_DIR):
        for f in glob.glob(os.path.join(LINK_DIR, "*")):
            os.remove(f)


def listing():
    devs = attached()
    if not devs:
        print("No lab disks attached. (labctl start-lab 4 creates them; after a restart run: disklab attach)")
        return
    print("Lab disk     Device          Size")
    for img, dev in sorted(devs.items()):
        name = os.path.basename(img)[:-4]
        size = os.path.getsize(img) // (1024 * 1024)
        print(f"/dev/lab/{name:<6} -> {dev:<12} {size} MB")
    print()
    print(sh(["lsblk", "-o", "NAME,SIZE,PTTYPE,FSTYPE,LABEL,MOUNTPOINTS"] + sorted(devs.values()), check=False))


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "list"
    if cmd in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    ensure_root(argv)
    if cmd == "list":
        listing()
    elif cmd == "refresh":
        refresh()
        listing()
    elif cmd == "create" and len(argv) == 4:
        create(argv[2], argv[3])
    elif cmd == "attach":
        attach()
    elif cmd == "destroy":
        destroy()
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
