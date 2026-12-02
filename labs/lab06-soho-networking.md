# Lab 6 · Networking for technicians: ports, protocols and the SOHO network

| | |
|---|---|
| **CompTIA A+ objectives** | Core 1 2.1 TCP/UDP ports and protocols · 2.2 networking hardware · 2.5 SOHO network configuration (DHCP, DNS, NAT) · 2.8 networking tools · 5.5 troubleshoot network issues (APIPA, no Internet, DNS) |
| **Time** | 2.5 hours |
| **You will be able to** | identify services by port, read a PC's IP settings, fix DHCP, DNS and gateway faults, and use ping, nslookup, nc and the DHCP log |

```bash
labctl hello 6
labctl start-lab 6
net topo
```

![Lab 6 topology](img/lab06-topology.svg)

This is a **real** small office/home office (SOHO) network: real router software, real DHCP and DNS server, real NAT. Three users have called the help desk:

| Who | Complaint |
|---|---|
| PC1 | "I've got no Internet at all. Windows says *No network access*." |
| PC2 | "Websites don't open, but the IT guy says the network is fine." |
| PC3 | "I can print, but I can't get to any website." |

---

## Part A · Ports and protocols

> **Know-how card: ports**
> - **What they are:** an IP address finds the **computer**; a **port number** finds the **service** on it. TCP is reliable (it sets up a connection and resends lost data); UDP is fast and fire-and-forget.
> - **Analogy:** the IP address is the office block's street address. The port is the department's room number: 25 is the post room, 80 the reception desk, 22 the server room.

The Internet server has a whole row of services. From PC2 (its IP works fine), scan for open TCP ports and read their greetings:

```bash
net PC2 nc -zv -w 1 203.0.113.10 20-3400 2>&1 | grep succeeded
net PC2 nc -w 2 203.0.113.10 21
net PC2 nc -w 2 203.0.113.10 22
net PC2 nc -w 2 203.0.113.10 25
net PC2 nc -w 2 203.0.113.10 110
net PC2 nc -w 2 203.0.113.10 143
```

In `my-work/answers/lab06.md`, complete the **ports table**. For each open port: the protocol name, what it does, TCP or UDP, and secure or not. Add the ports that don't greet you (80, 443, 389, 445, 3389), plus **53** (DNS), **67/68** (DHCP) and **161/162** (SNMP), which you'll meet below or in the exam.

| Port | Protocol | Purpose | TCP/UDP | Encrypted? |
|---|---|---|---|---|
| 21 | | | | |
| ... | | | | |

---

## Part B · PC1: "No network access"

![IP symptoms](img/lab06-ip-symptoms.svg)

```bash
net PC1 dhcp
net PC1 ip addr show e0
```

**What you should see:** *No DHCP server answered. PC1 gave itself an APIPA address: 169.254.x.y/16.*

> **Know-how card: APIPA**
> - **What it is:** *Automatic Private IP Addressing*. When a Windows PC (or this lab's PCs) gets no DHCP reply, it picks a **169.254.x.x** address. It can then talk only to other APIPA hosts: no gateway, no DNS, no Internet.
> - **What it tells you:** **DHCP failed.** It's not a DNS problem or a website problem. Look at the DHCP server, the cable/Wi-Fi, the switch port or the VLAN.

Investigate the router (it's the DHCP server):

```bash
net R1 pgrep -a dnsmasq          # is the DHCP/DNS service running at all?
cat my-work/lab06/dnsmasq.conf   # its settings
```

Start the service and try again:

```bash
net R1 dhcp-server my-work/lab06/dnsmasq.conf
net PC1 dhcp
sudo tail -5 /run/netlab/dnsmasq-R1.log
```

Still failing? Read the log line. Compare the **pool** in the config with the **LAN** in the topology. Fix the config file (open it from the Explorer), restart the service with the same `dhcp-server` command, and run `net PC1 dhcp` again.

**What you should see in the end:** `DHCP lease: 192.168.1.1xx/24  gateway 192.168.1.1  dns 192.168.1.1`, then:

```bash
net PC1 curl -s http://srv.isp.example
```

---

## Part C · PC2: "Websites don't open"

```bash
net PC2 ping -c 2 203.0.113.10        # by IP address
net PC2 nslookup srv.isp.example       # by name
net PC2 cat /etc/resolv.conf
```

> **Know-how card: DNS**
> - **What it is:** the phone book that turns names into IP addresses (UDP/TCP port 53). Clients learn their DNS server from DHCP option 6 or from static settings.
> - **The classic symptom:** pinging an IP works, but names fail. The network is fine, DNS isn't.

PC2 has **static** settings. Fix its DNS server so it uses the router, then test:

```bash
net PC2
echo "nameserver 192.168.1.1" > /etc/resolv.conf
nslookup srv.isp.example
curl -s http://srv.isp.example
exit
```

---

## Part D · PC3: "I can print, but no websites"

```bash
net PC3 curl -s http://192.168.1.50     # the printer's status page works
net PC3 ip route
net PC3 ping -c 2 192.168.1.254
```

> **Know-how card: default gateway**
> - **What it is:** the router address a PC sends everything to that isn't on its own subnet.
> - **The classic symptom:** local things (printer, file share) work, but nothing outside does.

Fix PC3's default gateway (`ip route replace default via ...`) and test with `curl http://srv.isp.example`.

---

## Windows corner

| Task | Windows | This lab |
|---|---|---|
| IP settings | `ipconfig /all` | `ip addr`, `ip route`, `cat /etc/resolv.conf` |
| Renew DHCP | `ipconfig /release` then `ipconfig /renew` | `net PC1 dhcp` |
| Flush DNS cache | `ipconfig /flushdns` | (no cache here) |
| Name lookup | `nslookup` | `nslookup`, `dig` |
| Path to a host | `tracert` | `traceroute` |
| Open connections | `netstat -an` | `ss -tan` |
| Test a port | `Test-NetConnection srv -Port 25` (PowerShell) | `nc -zv srv 25` |

---

## Questions

Write your answers in `my-work/answers/lab06.md` (the ports table first).

**Q1.** The ports table (Part A).

**Q2.** What does a 169.254.x.x address tell a technician? List three things you would check.

**Q3.** What exactly was wrong with the router's DHCP configuration, and how did the log help?

**Q4.** PC2 could ping 203.0.113.10 but not open srv.isp.example. Explain why, in terms of DNS.

**Q5.** Why could PC3 reach the printer but not the Internet?

**Q6.** The router translates every PC's private 192.168.1.x address to 198.51.100.2 on the way out. What is this called, and why is it needed?

**Q7.** Which protocols in your table send passwords in clear text, and what is the secure replacement for each?

---

## Key terms

| Term | Meaning |
|---|---|
| SOHO | Small office / home office: one router doing routing, DHCP, DNS, NAT, Wi-Fi |
| DHCP | Hands out IP address, mask, gateway and DNS server (UDP 67/68) |
| APIPA | 169.254.0.0/16 self-assigned address when DHCP fails |
| DNS | Name → IP address resolution (port 53) |
| Default gateway | The router used for all non-local traffic |
| NAT | Translating private addresses to the router's public address |

## Finish

```bash
labctl check 6
labctl submit 6
```
