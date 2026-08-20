#!/usr/bin/env python3
"""Generates the before/after architecture diagrams as self-contained SVG.
Hand-built (no graphviz dependency) so the exact layout is controlled and
reproducible — re-run this script any time the topology changes instead of
hand-editing the SVGs. Output: topology-before-flat.svg and
topology-after-segmented-hardened.svg in this same directory.
"""
import os

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

FONT = "font-family='Helvetica,Arial,sans-serif'"
COLORS = {
    "internet": "#fde2e2",
    "public": "#fff2cc",
    "app": "#dae8fc",
    "admin": "#d5e8d4",
    "vpn": "#e1d5e7",
    "fw": "#f8cecc",
    "host": "#ffffff",
    "allow": "#2e7d32",
    "deny": "#c62828",
    "border": "#333333",
    "text": "#1a1a1a",
}


def host_box(x, y, w, h, label, sublabel="", sublabel2=""):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='6' fill='{COLORS['host']}' stroke='{COLORS['border']}' stroke-width='1.5'/>"
    n_sub = (1 if sublabel else 0) + (1 if sublabel2 else 0)
    label_y = y + (16 if n_sub else h / 2 + 4)
    s += f"<text x='{x+w/2}' y='{label_y}' text-anchor='middle' {FONT} font-size='12' font-weight='600' fill='{COLORS['text']}'>{label}</text>"
    if sublabel:
        s += f"<text x='{x+w/2}' y='{label_y+15}' text-anchor='middle' {FONT} font-size='9' fill='#555'>{sublabel}</text>"
    if sublabel2:
        s += f"<text x='{x+w/2}' y='{label_y+28}' text-anchor='middle' {FONT} font-size='9' fill='#555'>{sublabel2}</text>"
    return s


def zone_box(x, y, w, h, label, fill):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='10' fill='{fill}' stroke='{COLORS['border']}' stroke-width='2' stroke-dasharray='6,3'/>"
    s += f"<text x='{x+10}' y='{y+18}' {FONT} font-size='13' font-weight='700' fill='{COLORS['text']}'>{label}</text>"
    return s


def arrow(x1, y1, x2, y2, color, label="", dashed=False, marker="arrow", lpos=0.5, loffset=0):
    dash = "stroke-dasharray='6,4'" if dashed else ""
    s = f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{color}' stroke-width='2.2' {dash} marker-end='url(#{marker})'/>"
    if label:
        mx, my = (x1 + (x2 - x1) * lpos), (y1 + (y2 - y1) * lpos + loffset)
        w = len(label) * 6.2 + 8
        s += f"<rect x='{mx-w/2}' y='{my-9}' width='{w}' height='14' fill='white' opacity='0.92' stroke='{color}' stroke-width='0.5'/>"
        s += f"<text x='{mx}' y='{my+2}' text-anchor='middle' {FONT} font-size='10' fill='{color}' font-weight='600'>{label}</text>"
    return s


DEFS = f"""
<defs>
  <marker id='arrow' markerWidth='10' markerHeight='10' refX='8' refY='3' orient='auto'>
    <path d='M0,0 L8,3 L0,6 Z' fill='{COLORS['allow']}'/>
  </marker>
  <marker id='arrowdeny' markerWidth='10' markerHeight='10' refX='8' refY='3' orient='auto'>
    <path d='M0,0 L8,3 L0,6 Z' fill='{COLORS['deny']}'/>
  </marker>
</defs>
"""


def svg_wrap(width, height, body, title):
    return f"""<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>
<rect width='{width}' height='{height}' fill='#fafafa'/>
{DEFS}
<text x='{width/2}' y='30' text-anchor='middle' {FONT} font-size='18' font-weight='700' fill='{COLORS['text']}'>{title}</text>
{body}
</svg>"""


# ============================================================
# DIAGRAM 1 — T1 flat (before)
# ============================================================
def build_flat():
    W, H = 980, 560
    body = ""
    # Internet / attacker
    body += zone_box(30, 200, 180, 90, "INTERNET (untrusted)", COLORS["internet"])
    body += host_box(55, 235, 130, 40, "attacker", "172.20.0.10")

    # single flat network box
    body += zone_box(260, 60, 690, 460, "t1-flat-net — 172.20.0.0/16 (ONE Docker network, no filtering)", "#f5f5f5")

    hosts = [
        ("edge-proxy", "172.20.1.10", ":80 published", 300, 100),
        ("dvwa-app", "172.20.1.11", "DVWA, low security", 300, 175),
        ("dvwa-db", "172.20.1.12", "MariaDB", 300, 250),
        ("app-api", "172.20.2.11", "Flask API :8080", 590, 100),
        ("app-db", "172.20.2.12", "MariaDB", 590, 175),
        ("admin-bastion", "172.20.3.10", "sshd, PasswordAuth=yes", 590, 250),
        ("vpn-client-sim", "172.20.4.10", "(no VPN gate here)", 445, 325),
    ]
    for label, ip, sub, x, y in hosts:
        body += host_box(x, y, 200, 55, label, ip, sub)

    # single representative bundle of arrows, one shared label
    targets_y = [127, 202, 277, 127, 202, 277, 352]
    targets_x = [300, 300, 300, 590, 590, 590, 445]
    for tx, ty in zip(targets_x, targets_y):
        body += arrow(185, 245, tx, ty, COLORS["deny"], marker="arrowdeny")
    body += f"<rect x='195' y='190' width='168' height='18' fill='white' opacity='0.95' stroke='{COLORS['deny']}' stroke-width='0.5'/>"
    body += f"<text x='279' y='203' text-anchor='middle' {FONT} font-size='11' fill='{COLORS['deny']}' font-weight='700'>any host, any port — no filter</text>"

    body += f"<text x='300' y='430' {FONT} font-size='13' fill='{COLORS['deny']}' font-weight='700'>No fw-gateway. No IDS. No inter-zone boundary at all —</text>"
    body += f"<text x='300' y='450' {FONT} font-size='13' fill='{COLORS['deny']}' font-weight='700'>every host can reach every other host, on every port.</text>"
    body += f"<text x='300' y='475' {FONT} font-size='11' fill='#555'>(Docker's own default bridge isolation is the only boundary — none exists</text>"
    body += f"<text x='300' y='491' {FONT} font-size='11' fill='#555'>between these 7 containers: they all share t1-flat-net.)</text>"

    return svg_wrap(W, H, body, "T1 — Topologie plate («avant»)")


# ============================================================
# DIAGRAM 2 — T2/T3 segmented (+hardened) (after)
# ============================================================
def build_segmented():
    W, H = 1220, 800
    body = ""

    # fw-gateway central
    fw_x, fw_y, fw_w, fw_h = 400, 380, 210, 120
    body += f"<rect x='{fw_x}' y='{fw_y}' width='{fw_w}' height='{fw_h}' rx='10' fill='{COLORS['fw']}' stroke='{COLORS['border']}' stroke-width='2.5'/>"
    body += f"<text x='{fw_x+fw_w/2}' y='{fw_y+24}' text-anchor='middle' {FONT} font-size='13' font-weight='700'>fw-gateway</text>"
    body += f"<text x='{fw_x+fw_w/2}' y='{fw_y+42}' text-anchor='middle' {FONT} font-size='10'>nftables — default-drop</text>"
    body += f"<text x='{fw_x+fw_w/2}' y='{fw_y+56}' text-anchor='middle' {FONT} font-size='10'>+ explicit allow-list</text>"
    body += f"<text x='{fw_x+fw_w/2}' y='{fw_y+76}' text-anchor='middle' {FONT} font-size='10' font-weight='700' fill='#7b1fa2'>T3 only: Suricata IDS</text>"
    body += f"<text x='{fw_x+fw_w/2}' y='{fw_y+92}' text-anchor='middle' {FONT} font-size='9' fill='#555'>af-packet on all 5 zone interfaces</text>"
    body += f"<text x='{fw_x+fw_w/2}' y='{fw_y+108}' text-anchor='middle' {FONT} font-size='9' fill='#555'>sole multi-homed container: 1 iface/zone</text>"

    # 5 zones around it
    body += zone_box(30, 380, 220, 120, "ZONE INTERNET", COLORS["internet"])
    body += host_box(55, 425, 170, 45, "attacker", "172.20.0.10")

    body += zone_box(760, 40, 270, 210, "ZONE PUBLIC — 172.20.1.0/24", COLORS["public"])
    body += host_box(785, 70, 220, 42, "edge-proxy :80", "published: host :8081/8082/8083")
    body += host_box(785, 118, 220, 42, "dvwa-app", "DVWA, low security")
    body += host_box(785, 166, 220, 42, "dvwa-db", "MariaDB")

    body += zone_box(760, 270, 270, 150, "ZONE APP — 172.20.2.0/24", COLORS["app"])
    body += host_box(785, 300, 220, 42, "app-api :8080", "Flask, least-priv DB user")
    body += host_box(785, 348, 220, 42, "app-db", "MariaDB")

    body += zone_box(760, 440, 270, 100, "ZONE ADMIN — 172.20.3.0/24", COLORS["admin"])
    body += host_box(785, 470, 220, 50, "admin-bastion :22", "T3: PasswordAuth=no", "T3: fail2ban tuned")

    body += zone_box(760, 560, 270, 100, "ZONE VPN — 172.20.4.0/24", COLORS["vpn"])
    body += host_box(785, 590, 220, 50, "vpn-client-sim", "admin workstation,", "post-WireGuard position")

    # --- allow arrows (green, solid) ---
    body += arrow(190, 440, 400, 420, COLORS["allow"], "tcp/80", marker="arrow", lpos=0.5, loffset=-10)
    body += arrow(610, 415, 785, 95, COLORS["allow"], "tcp/80 only", marker="arrow", lpos=0.62, loffset=-8)
    body += arrow(785, 310, 610, 435, COLORS["allow"], "tcp/8080 only", marker="arrow", lpos=0.38, loffset=10)
    body += arrow(610, 460, 785, 490, COLORS["allow"], "tcp/22, bastion->public/app", marker="arrow", lpos=0.5, loffset=-10)
    body += arrow(785, 600, 610, 470, COLORS["allow"], "tcp/22, VPN->bastion only", marker="arrow", lpos=0.45, loffset=14)

    # --- deny arrows (red, dashed) — routed OUTSIDE the zone boxes (right
    # edge of zone boxes is at x=1030) so they never cross host-box text;
    # short stub lines tie each one back to its real source/destination zone.
    body += f"<line x1='1030' y1='166' x2='1060' y2='166' stroke='{COLORS['deny']}' stroke-width='1.5' stroke-dasharray='4,3'/>"  # dvwa-db
    body += f"<line x1='1030' y1='300' x2='1060' y2='300' stroke='{COLORS['deny']}' stroke-width='1.5' stroke-dasharray='4,3'/>"  # app-db
    body += arrow(1060, 166, 1060, 300, COLORS["deny"], "DB-bypass: blocked", dashed=True, marker="arrowdeny", lpos=0.5, loffset=0)

    body += f"<line x1='1030' y1='140' x2='1130' y2='140' stroke='{COLORS['deny']}' stroke-width='1.5' stroke-dasharray='4,3'/>"  # dvwa-app
    body += f"<line x1='1030' y1='465' x2='1130' y2='465' stroke='{COLORS['deny']}' stroke-width='1.5' stroke-dasharray='4,3'/>"  # admin-bastion
    body += arrow(1130, 140, 1130, 465, COLORS["deny"], "lateral movement: blocked", dashed=True, marker="arrowdeny", lpos=0.5, loffset=0)

    body += arrow(130, 425, 785, 495, COLORS["deny"], "direct-to-admin: blocked", dashed=True, marker="arrowdeny", lpos=0.28, loffset=-14)

    body += f"<text x='30' y='710' {FONT} font-size='12' fill='{COLORS['text']}'>Every arrow above is enforced by firewall/nftables/ruleset.nft on fw-gateway — the single multi-homed container every zone routes through.</text>"
    body += f"<text x='30' y='730' {FONT} font-size='12' fill='{COLORS['text']}'>T2 = this network layout only. T3 = this + Suricata (shown) + ansible/site.yml host hardening on all 6 non-router hosts.</text>"
    body += f"<text x='30' y='760' {FONT} font-size='11' fill='#2e7d32' font-weight='700'>— green solid = allowed, explicit rule</text>"
    body += f"<text x='30' y='778' {FONT} font-size='11' fill='#c62828' font-weight='700'>- - red dashed = denied, explicitly logged (evidence/*/*/fw_counters_after.txt)</text>"

    return svg_wrap(W, H, body, "T2 / T3 — Topologie segmentée (+ durcie en T3) («après»)")


with open(os.path.join(OUT_DIR, "topology-before-flat.svg"), "w") as f:
    f.write(build_flat())
with open(os.path.join(OUT_DIR, "topology-after-segmented-hardened.svg"), "w") as f:
    f.write(build_segmented())

print("wrote topology-before-flat.svg and topology-after-segmented-hardened.svg")
