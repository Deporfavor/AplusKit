#!/bin/bash
# sysinfo.sh - a first help-desk script.
# It must print exactly these three lines (with real values):
#   Hostname: <the computer's name>
#   IPv4: <the main IPv4 address>
#   Disk free: <free space on / , e.g. 21G>
# Hints: hostname   |   hostname -I | awk '{print $1}'   |   df -h / | awk 'NR==2 {print $4}'

echo "Hostname: ___"
