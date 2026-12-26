"""Draws docs/architecture.svg: how a change in Git reaches the EKS cluster, as an animated flow.

    python3 docs/make_architecture_svg.py

Standard library only. The SVG animates with CSS and SMIL (no scripts), so it plays inside the README on GitHub.
One loop lasts CYCLE seconds: a change is pushed to Git, ArgoCD syncs it to the cluster, and a request from the
browser goes through the Ingress to the frontend, the backend and the database.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent / "architecture.svg"
W = 1100

BG, CARD, BORDER, TEXT, MUTED = "#0d1117", "#161b22", "#30363d", "#e6edf3", "#7d8590"
GREEN, BLUE, PURPLE, GRAY, ORANGE = "#3fb950", "#2f81f7", "#a371f7", "#8b949e", "#f0883e"

# 16x16 stroke icons, drawn for this diagram
ICON = {
    "git": '<circle cx="4" cy="3.5" r="1.8"/><circle cx="4" cy="12.5" r="1.8"/><circle cx="12" cy="5.5" r="1.8"/><path d="M4 5.3v5.4M12 7.3c0 2.6-3.2 2.4-6.3 3.6"/>',
    "file": '<path d="M4 1.5h5l3 3v10H4z"/><path d="M9 1.5v3h3M6 8h4M6 11h4"/>',
    "sync": '<path d="M13.5 8a5.5 5.5 0 0 1-9.6 3.7M2.5 8a5.5 5.5 0 0 1 9.6-3.7"/><path d="M12.3 1.8v2.7H9.6M3.7 14.2v-2.7h2.7"/>',
    "layers": '<path d="M8 1.5 14.5 5 8 8.5 1.5 5z"/><path d="m1.5 8 6.5 3.5L14.5 8M1.5 11 8 14.5 14.5 11"/>',
    "box": '<path d="M8 1.5 14 4.5v7L8 14.5 2 11.5v-7z"/><path d="M2 4.5 8 7.5l6-3M8 7.5v7"/>',
    "db": '<ellipse cx="8" cy="3.8" rx="5.5" ry="2.3"/><path d="M2.5 3.8v8.4c0 1.3 2.5 2.3 5.5 2.3s5.5-1 5.5-2.3V3.8M2.5 8c0 1.3 2.5 2.3 5.5 2.3s5.5-1 5.5-2.3"/>',
    "globe": '<circle cx="8" cy="8" r="6.5"/><path d="M1.5 8h13M8 1.5c2 2 2.6 4 2.6 6.5S10 12.5 8 14.5c-2-2-2.6-4-2.6-6.5S6 3.5 8 1.5z"/>',
    "route": '<circle cx="3" cy="8" r="1.6"/><path d="M4.6 8H8M8 8l2.5-4H14M8 8l2.5 4H14"/>',
    "code": '<path d="m5.5 4.5-3.5 3.5 3.5 3.5M10.5 4.5 14 8l-3.5 3.5"/>',
    "server": '<rect x="2" y="2.5" width="12" height="4.5" rx="1"/><rect x="2" y="9" width="12" height="4.5" rx="1"/><path d="M4.6 4.8h.1M4.6 11.3h.1"/>',
    "check": '<circle cx="8" cy="8" r="6.5"/><path d="m5 8.2 2.1 2.1L11 6"/>',
    "flask": '<path d="M6 1.5h4M6.5 1.5v4L2.8 12.6a1.3 1.3 0 0 0 1.2 1.9h8a1.3 1.3 0 0 0 1.2-1.9L9.5 5.5v-4M4.6 10h6.8"/>',
    "upload": '<path d="M8 11V2.5M4.5 6 8 2.5 11.5 6M2.5 11v2.5h11V11"/>',
    "play": '<circle cx="8" cy="8" r="6.5"/><path d="M6.5 5.5 10.5 8l-4 2.5z" fill="currentColor"/>',
    "chart": '<path d="M2 14h12M4.5 14V9M8 14V4M11.5 14V7"/>',
    "lock": '<rect x="3" y="7" width="10" height="7.5" rx="1.5"/><path d="M5 7V5a3 3 0 0 1 6 0v2"/>',
    "sliders": '<path d="M2 4.5h6.5M12.5 4.5H14M2 11.5h1.5M7.5 11.5H14"/><circle cx="10.5" cy="4.5" r="1.8"/><circle cx="5.5" cy="11.5" r="1.8"/>',
    "terminal": '<rect x="1.5" y="2.5" width="13" height="11" rx="1.5"/><path d="m4.5 6 2.5 2-2.5 2M8.5 10.5h3"/>',
}

css, body = [], []


def pct(t):
    return round(100 * t / CYCLE, 2)


def icon(name, x, y, color, size=16):
    s = size / 16
    return (f'<g transform="translate({x},{y}) scale({s})" fill="none" stroke="{color}" stroke-width="1.5" '
            f'stroke-linecap="round" stroke-linejoin="round" color="{color}">{ICON[name]}</g>')


def card(cid, x, y, w, h, title, sub, color, start, ico):
    """A step. Its frame lights up in its own colour at `start` seconds and stays lit until the loop restarts."""
    a = pct(start)
    css.append(f"@keyframes b{cid}{{0%,{a}%{{stroke:{BORDER}}}{round(a + 1.5, 2)}%,96%{{stroke:{color}}}100%{{stroke:{BORDER}}}}}"
               f"#c{cid}{{animation:b{cid} {CYCLE}s linear infinite}}")
    cy = y + h / 2
    body.append(
        f'<rect id="c{cid}" x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{CARD}" stroke="{BORDER}" stroke-width="1.5"/>'
        f'<rect x="{x}" y="{y + 10}" width="3" height="{h - 20}" rx="1.5" fill="{color}"/>'
        f'{icon(ico, x + 16, cy - 21, color)}'
        f'<text x="{x + 40}" y="{cy - 8}" fill="{TEXT}" font-size="15" font-weight="600">{title}</text>'
        f'<text x="{x + 16}" y="{cy + 15}" fill="{MUTED}" font-size="12.5">{sub}</text>')


def frame(x, y, w, h, label, color, ico):
    """A dashed boundary around the things that live in one place (an AWS account, a cluster)."""
    body.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{color}" fill-opacity="0.05" stroke="{color}" '
                f'stroke-opacity="0.55" stroke-width="1.2" stroke-dasharray="5 5"/>'
                f'{icon(ico, x + 14, y + 10, color, 14)}'
                f'<text x="{x + 36}" y="{y + 22}" fill="{color}" font-size="12.5" font-weight="600">{label}</text>')


def wire(pts, color, start=0.0, dur=0.6, dashed=False, dot=True):
    """A connector with an arrow head, and a dot that travels along it between `start` and `start + dur`."""
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    dash = ' stroke-dasharray="6 6"' if dashed else ""
    body.append(f'<path d="{d}" fill="none" stroke="{BORDER}" stroke-width="2"{dash} marker-end="url(#arrow)"/>')
    if not dot:
        return
    s, e = round(start / CYCLE, 4), round((start + dur) / CYCLE, 4)
    body.append(
        f'<circle r="5" fill="{color}" opacity="0">'
        f'<animateMotion dur="{CYCLE}s" repeatCount="indefinite" path="{d}" keyPoints="0;0;1;1" keyTimes="0;{s};{e};1" calcMode="linear"/>'
        f'<animate attributeName="opacity" dur="{CYCLE}s" repeatCount="indefinite" values="0;0;1;1;0;0" '
        f'keyTimes="0;{s};{round(s + 0.002, 4)};{e};{round(e + 0.002, 4)};1"/></circle>')


def label(x, y, text, color=MUTED, size=12.5, weight=400, anchor="start"):
    body.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{text}</text>')


def header(ico, title, sub, pill, pill_w):
    body.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{BG}" stroke="{BORDER}"/>')
    body.append(icon(ico, 30, 26, TEXT, 20))
    body.append(f'<text x="60" y="42" fill="{TEXT}" font-size="18" font-weight="600">{title}</text>')
    body.append(f'<text x="{60 + TITLE_W}" y="42" fill="{MUTED}" font-size="14">{sub}</text>')
    px = W - 30 - pill_w
    body.append(f'<rect x="{px}" y="22" width="{pill_w}" height="28" rx="14" fill="{CARD}" stroke="{BORDER}"/>'
                f'{icon("lock", px + 14, 28, GREEN)}<text x="{px + 38}" y="41" fill="{TEXT}" font-size="12.5">{pill}</text>')
    body.append(f'<line x1="20" y1="70" x2="{W - 20}" y2="70" stroke="{BORDER}"/>')


def legend(items, x, y, gaps):
    for (name, color), gap in zip(items, gaps):
        body.append(f'<circle cx="{x + gap + 7}" cy="{y}" r="6" fill="{color}"/>'
                    f'<text x="{x + gap + 19}" y="{y + 5}" fill="{TEXT}" font-size="13.5">{name}</text>')


def note(x, y, w, text):
    body.append(f'<rect x="{x}" y="{y}" width="{w}" height="38" rx="8" fill="#0f2a1a" stroke="#238636"/>'
                f'{icon("check", x + 14, y + 11, GREEN)}<text x="{x + 40}" y="{y + 24}" fill="{TEXT}" font-size="14">{text}</text>')


def write(title, foot):
    body.append(f'<text x="30" y="{H - 22}" fill="{MUTED}" font-size="12.5">{foot}</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
           f'font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif">'
           f'<title>{title}</title>'
           f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
           f'<path d="M0,0.8 L9,5 L0,9.2z" fill="{MUTED}"/></marker></defs>'
           f'<style>{"".join(css)}</style>' + "".join(body) + "</svg>")
    OUT.write_text(svg)
    print(f"wrote {OUT.name}: {len(svg) // 1024} KB")


H = 590
CYCLE = 14.0
TITLE_W = 232

header("sync", "GitOps on Amazon EKS", "Git is the single source of truth · ArgoCD keeps the cluster in sync",
       "Terraform builds the AWS side", 236)

# ---------------------------------------------------------------- row 1: a change travels from Git to the cluster
Y1, CH = 100, 62
card(1, 30, Y1, 190, CH, "Git push", "new image tag", BLUE, 0.3, "git")
card(2, 255, Y1, 235, CH, "This repository", "Helm charts + ArgoCD apps", BLUE, 1.6, "file")
card(3, 525, Y1, 235, CH, "ArgoCD", "watches the main branch", PURPLE, 3.0, "sync")
card(4, 795, Y1, 275, CH, "Sync + self-heal", "applies charts, reverts manual edits", PURPLE, 4.4, "layers")
mid = Y1 + CH / 2
wire([(220, mid), (253, mid)], BLUE, 0.9)
wire([(490, mid), (523, mid)], BLUE, 2.3)
wire([(760, mid), (793, mid)], PURPLE, 3.7)

# ---------------------------------------------------------------- the AWS side
frame(245, 205, 825, 300, "AWS · VPC, EKS, RDS and ECR are created by Terraform", ORANGE, "server")
frame(265, 245, 555, 245, "Amazon EKS · worker nodes in private subnets", BLUE, "layers")
wire([(808, Y1 + CH), (808, 243)], PURPLE, 5.0, 0.7)

card(5, 30, 235, 190, CH, "Build image", "app repo, by hand", GRAY, 0.3, "box")
card(6, 30, 320, 190, CH, "Amazon ECR", "frontend + backend images", ORANGE, 1.6, "db")
card(7, 30, 405, 190, CH, "Browser", "HTTP via load balancer", GREEN, 7.6, "globe")
wire([(125, 297), (125, 318)], GRAY, 0.9, 0.5)
wire([(220, 351), (263, 351)], ORANGE, 6.0, 0.6, dashed=True)

card(8, 285, 405, 200, CH, "NGINX Ingress", "routes / and /api", GREEN, 8.8, "route")
card(9, 545, 285, 255, CH, "Frontend", "React, served by nginx", GREEN, 10.0, "code")
card(10, 545, 375, 255, CH, "Backend", "FastAPI · Secret from Terraform", GREEN, 10.0, "terminal")
card(11, 850, 375, 200, CH, "RDS PostgreSQL", "private subnets", ORANGE, 11.4, "db")
wire([(220, 436), (283, 436)], GREEN, 8.2)
wire([(485, 436), (515, 436), (515, 316), (543, 316)], GREEN, 9.3, 0.7)
wire([(515, 406), (543, 406)], GREEN, 9.6, 0.4)
wire([(800, 406), (848, 406)], ORANGE, 10.8)
label(270, 346, "image pull", ORANGE, 12)

# ---------------------------------------------------------------- legend
legend([("Git", BLUE), ("GitOps", PURPLE), ("Application", GREEN), ("AWS", ORANGE), ("By hand", GRAY)], 30, 532, [0, 70, 165, 290, 365])
note(560, 513, 510, "A manual change in the cluster is reverted automatically.")
write("AWS EKS GitOps Platform: how a change in Git reaches the cluster",
      "Today the images are built and pushed by hand; a pipeline for that step is planned.")
