#!/usr/bin/env python3
"""portsim - pretend Internet services for the ports-and-protocols lab.
Listens on well-known TCP ports and answers with the greeting (banner) that the
real service would send, so you can identify services with nc."""
import socket, threading, sys

BANNERS = {
    21: b"220 (vsFTPd 3.0.5) FTP server ready\r\n",
    22: b"SSH-2.0-OpenSSH_9.6p1 Ubuntu-3ubuntu13\r\n",
    23: b"\r\nUbuntu 24.04 LTS\r\nsrv login: ",
    25: b"220 mail.isp.example ESMTP Postfix\r\n",
    110: b"+OK Dovecot ready (POP3)\r\n",
    143: b"* OK [CAPABILITY IMAP4rev1 STARTTLS] Dovecot ready.\r\n",
    389: b"",
    443: b"",
    445: b"",
    3389: b"",
}


def serve(port, banner):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", port))
    s.listen(16)
    while True:
        conn, _ = s.accept()
        try:
            if banner:
                conn.sendall(banner)
            conn.settimeout(2)
            try:
                conn.recv(256)
            except OSError:
                pass
        finally:
            conn.close()


for p, b in BANNERS.items():
    threading.Thread(target=serve, args=(p, b), daemon=True).start()
threading.Event().wait()
