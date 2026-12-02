# A+ Lab Kit - one Ubuntu machine that becomes a repair bench, a set of virtual
# disks, a small office network and a "customer PC" to clean up.
FROM mcr.microsoft.com/devcontainers/base:ubuntu-24.04

ENV DEBIAN_FRONTEND=noninteractive

# Networking labs (same engine as the CCNA kit) + storage + OS + security tools.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      frr frr-pythontools \
      iproute2 iputils-ping iputils-tracepath traceroute tcpdump tshark \
      dnsmasq-base iptables conntrack dnsutils netcat-openbsd ethtool curl \
      parted fdisk gdisk dosfstools exfatprogs ntfs-3g e2fsprogs \
      smartmontools lshw pciutils usbutils dmidecode util-linux \
      cron acl htop psmisc procps \
      python3 jq less nano \
 && rm -rf /var/lib/apt/lists/*

RUN apt-get update \
 && for p in udhcpc busybox; do apt-get install -y --no-install-recommends "$p" || echo "optional package $p skipped"; done \
 && rm -rf /var/lib/apt/lists/*

RUN sed -i 's/=yes/=no/' /etc/frr/daemons || true \
 && mkdir -p /var/log/frr /run/netlab /var/lib/aplus \
 && chown frr:frr /var/log/frr
