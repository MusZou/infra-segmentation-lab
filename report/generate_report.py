#!/usr/bin/env python3
"""Builds report/infra-segmentation-lab-report.pdf from the project's own
research/evidence (ARCHITECTURE.md, results/metrics-summary.md,
docs/*.md, evidence/*, docs/diagrams/*.png) — no content here is invented,
every figure and log excerpt is copied from files already in this repo.
"""
import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    Image, KeepTogether, HRFlowable, ListFlowable, ListItem
)
from reportlab.platypus.flowables import Flowable
from reportlab.pdfgen import canvas as pdfcanvas

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "infra-segmentation-lab-report.pdf")
DIAG = os.path.join(ROOT, "docs", "diagrams")

NAVY = colors.HexColor("#1a2744")
ACCENT = colors.HexColor("#2e7d32")
DENY = colors.HexColor("#c62828")
GREY = colors.HexColor("#555555")
LIGHTBG = colors.HexColor("#f5f5f5")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle("H1Custom", parent=styles["Heading1"], textColor=NAVY, spaceBefore=18, spaceAfter=10, fontSize=17))
styles.add(ParagraphStyle("H2Custom", parent=styles["Heading2"], textColor=NAVY, spaceBefore=14, spaceAfter=8, fontSize=13.5))
styles.add(ParagraphStyle("H3Custom", parent=styles["Heading3"], textColor=NAVY, spaceBefore=10, spaceAfter=6, fontSize=11.5))
styles.add(ParagraphStyle("BodyJust", parent=styles["BodyText"], alignment=TA_JUSTIFY, fontSize=9.7, leading=14, spaceAfter=8))
styles.add(ParagraphStyle("Small", parent=styles["BodyText"], fontSize=8.3, leading=11.5, textColor=GREY))
styles.add(ParagraphStyle("CodeBlock", parent=styles["Code"], fontSize=7.6, leading=10.2, backColor=LIGHTBG, borderPadding=6, fontName="Courier"))
styles.add(ParagraphStyle("Caption", parent=styles["BodyText"], fontSize=8.3, textColor=GREY, alignment=TA_CENTER, spaceBefore=4, spaceAfter=12))
styles.add(ParagraphStyle("CoverTitle", parent=styles["Title"], fontSize=25, textColor=NAVY, spaceAfter=6))
styles.add(ParagraphStyle("CoverSub", parent=styles["Normal"], fontSize=13, textColor=GREY, alignment=TA_CENTER, spaceAfter=4))

def P(text, style="BodyJust"):
    return Paragraph(text, styles[style])

def H1(text):
    return Paragraph(text, styles["H1Custom"])

def H2(text):
    return Paragraph(text, styles["H2Custom"])

def H3(text):
    return Paragraph(text, styles["H3Custom"])

def code(text):
    escaped = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return Paragraph(escaped.replace("\n", "<br/>"), styles["CodeBlock"])

def rule():
    return HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#cccccc"), spaceBefore=4, spaceAfter=10)

def data_table(rows, col_widths=None, header=True, small=False):
    fs = 7.6 if small else 8.6
    t = Table(rows, colWidths=col_widths, repeatRows=1 if header else 0)
    style = [
        ("FONTSIZE", (0, 0), (-1, -1), fs),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, colors.HexColor("#fafafa")]),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]
    t.setStyle(TableStyle(style))
    return t


def verdict_cell(text):
    """Wraps table cell text as a Paragraph so long strings wrap properly."""
    color = "#2e7d32" if any(k in text for k in ["ALLOW", "bloqu", "filtered", "BLOCKED"]) else \
            "#c62828" if any(k in text for k in ["REACHABLE", "open", "cassé", "CALLBACK_SUCCEEDED"]) else "#1a1a1a"
    # Display '_' as a space so long SCREAMING_SNAKE_CASE tokens (e.g. CALLBACK_SUCCEEDED) wrap
    # at a natural word boundary instead of reportlab hard-breaking mid-word. (A zero-width space
    # was tried first to keep the underscore visible, but the base14 Helvetica-Bold font has no
    # glyph for U+200B and renders it as a visible tofu box — worse than the problem it fixed.)
    display = text.replace("_", " ")
    return Paragraph(f"<font color='{color}'><b>{display}</b></font>", ParagraphStyle("cell", fontSize=8.4, leading=10.5))


def para_cell(text, size=8.4):
    return Paragraph(text, ParagraphStyle("cell2", fontSize=size, leading=size + 2.2))


story = []

# ============================================================ COVER
story.append(Spacer(1, 5 * cm))
story.append(P("Infrastructure segmentée, VPN, IDS et durcissement CIS", "CoverTitle"))
story.append(P("Démonstration mesurée avant / après sur un kill chain complet", "CoverSub"))
story.append(P("et 3 scénarios d'attaque indépendants, rejoués sur 3 topologies", "CoverSub"))
story.append(Spacer(1, 1.2 * cm))
story.append(HRFlowable(width="40%", thickness=1.2, color=NAVY, hAlign="CENTER", spaceAfter=14))
story.append(P("Projet 3 — Portfolio Cybersécurité", "CoverSub"))
story.append(P("Ingénieur Sécurité Réseaux &amp; Systèmes / Infrastructure Security Engineer", "CoverSub"))
story.append(Spacer(1, 3 * cm))
story.append(P("Mustapha Zouaoui", "CoverSub"))
story.append(P("Août 2026", "CoverSub"))
story.append(Spacer(1, 2 * cm))
story.append(P("Dépôt : github.com/MusZou/infra-segmentation-lab", "Small"))
story.append(PageBreak())

# ============================================================ EXEC SUMMARY
story.append(H1("Résumé exécutif"))
story.append(P(
    "Ce projet construit une infrastructure segmentée de bout en bout — 5 zones réseau isolées, un "
    "pare-feu nftables appliquant une politique explicite et justifiée entre elles, un accès "
    "administrateur par VPN WireGuard, une sonde de détection réseau Suricata, et un durcissement "
    "système automatisé mappé sur le CIS Ubuntu 24.04 LTS Benchmark — puis en mesure l'effet réel plutôt "
    "que de le décrire. La même chaîne d'attaque complète (reconnaissance, exploitation web, mouvement "
    "latéral, brute-force administrateur) et trois scénarios indépendants sont rejoués à l'identique sur "
    "trois topologies : une topologie plate sans aucun contrôle, une topologie segmentée, et une "
    "topologie segmentée et durcie."
))
story.append(P(
    "Les résultats montrent que la segmentation réseau seule neutralise déjà quatre des cinq axes "
    "d'attaque testés — reconnaissance, mouvement latéral, contournement de base de données, "
    "exfiltration — sans modifier une seule ligne des images applicatives. Le durcissement système "
    "n'ajoute rien à ces quatre axes-là, déjà neutralisés, mais ferme le seul qui restait ouvert : une "
    "position réseau déjà légitime (par exemple des identifiants VPN compromis) combinée à un mot de "
    "passe administrateur faible. Cette complémentarité — la segmentation et le durcissement système "
    "protègent contre des scénarios différents, ni identiques ni redondants — est le résultat central de "
    "ce rapport, et chaque affirmation qui suit est reliée à une commande réellement exécutée et à son "
    "fichier de preuve dans le dépôt (<font face='Courier'>evidence/</font>)."
))
story.append(P(
    "Trois comportements techniques réels et non triviaux ont été identifiés et corrigés pendant la "
    "construction du labo — une interaction méconnue entre le filtrage réseau natif de Docker et un "
    "conteneur routeur multi-zone, une limitation de <font face='Courier'>/proc/sys</font> en lecture "
    "seule dans un conteneur qui invalidait silencieusement une classe entière de durcissement appliqué "
    "par un outil d'automatisation, et une interaction entre PAM et le verrouillage de mot de passe qui "
    "bloquait l'authentification par clé SSH. Les trois sont documentés avec leur diagnostic complet en "
    "section 8 : ils illustrent une méthodologie de vérification systématique plutôt que la confiance "
    "aveugle dans une configuration qui \"a l'air\" correcte."
))
story.append(PageBreak())

# ============================================================ TOC (simple, manual)
story.append(H1("Sommaire"))
toc_rows = [
    ["1.", "Objectifs et périmètre", "4"],
    ["2.", "Architecture", "5"],
    ["3.", "Méthodologie", "8"],
    ["4.", "Démonstration avant / après — kill chain", "9"],
    ["5.", "Scénarios d'attaque indépendants", "10"],
    ["6.", "Détection réseau (IDS)", "11"],
    ["7.", "Durcissement système (CIS)", "12"],
    ["8.", "Trois trouvailles techniques", "13"],
    ["9.", "Limites assumées", "14"],
    ["10.", "Recommandations", "15"],
    ["11.", "Conclusion", "16"],
]
t = Table(toc_rows, colWidths=[1.2 * cm, 13 * cm, 2 * cm])
t.setStyle(TableStyle([
    ("FONTSIZE", (0, 0), (-1, -1), 10.5),
    ("TOPPADDING", (0, 0), (-1, -1), 5),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#dddddd")),
]))
story.append(t)
story.append(PageBreak())

# ============================================================ 1. OBJECTIFS
story.append(H1("1. Objectifs et périmètre"))
story.append(P(
    "Troisième projet d'un portfolio de cybersécurité destiné à des candidatures pour des postes "
    "d'ingénieur sécurité réseaux &amp; systèmes / infrastructure security engineer, après un test "
    "d'intrusion applicatif (OWASP Juice Shop, 13 vulnérabilités documentées) et un labo de détection "
    "SOC (17 règles Sigma originales, moteur de détection Python, 18 techniques MITRE ATT&amp;CK "
    "couvertes). Les deux premiers projets évaluent respectivement une application et une capacité de "
    "détection après coup ; celui-ci change délibérément d'angle pour couvrir la brique manquante d'un "
    "profil infrastructure : construire un environnement segmenté et démontrer, avec preuve, ce que "
    "cette segmentation empêche réellement."
))
story.append(H2("Exigences"))
story.append(P(
    "Le cahier des charges fixé pour ce projet demandait explicitement : une infrastructure segmentée en "
    "zones (publique/application/admin au minimum) avec un pare-feu réel appliquant des règles de "
    "filtrage explicites et justifiées entre zones ; un accès administrateur distant sécurisé par VPN ; "
    "une détection réseau (IDS) observant le trafic inter-zones ; un durcissement système des machines "
    "mappé sur un référentiel reconnu (CIS Benchmarks), automatisé plutôt que manuel ; une démonstration "
    "mesurable avant/après avec la même attaque simulée rejouée sur une topologie plate puis sur la "
    "topologie segmentée/durcie, preuve à l'appui que l'attaque est bloquée ou contenue dans le second "
    "cas ; des schémas d'architecture avant/après ; et deux livrables finaux — ce rapport, et un dépôt "
    "GitHub structuré et publiable en l'état."
))
story.append(H2("Contrainte de conception"))
story.append(P(
    "Une tentative précédente de ce même projet, dans un environnement de sandbox similaire, avait "
    "échoué en visant une architecture reposant sur un hyperviseur réel et des appliances virtuelles "
    "lourdes (pfSense/OPNsense en VM complète avec plusieurs interfaces réseau physiques) — une approche "
    "qui suppose des ressources et des capacités de virtualisation imbriquée que ce type d'environnement "
    "ne fournit pas. Ce projet part donc d'une contrainte assumée dès le départ : construire quelque "
    "chose de réellement exécutable dans une session de développement conteneurisée, tout en conservant "
    "une rigueur technique réelle plutôt qu'une simulation de façade. Le choix retenu — détaillé en "
    "section 2 — utilise des conteneurs Docker avec des réseaux isolés simulant les zones/VLANs et "
    "nftables comme pare-feu, un mécanisme dont le fonctionnement interne (espaces de noms réseau Linux, "
    "vraies règles de filtrage avec compteurs de paquets) est le même que celui utilisé par une grande "
    "partie des plateformes de micro-segmentation logicielle en production aujourd'hui."
))
story.append(H2("Périmètre et légalité"))
story.append(P(
    "L'ensemble du labo est auto-hébergé et isolé : aucune cible tierce, aucun système en dehors des "
    "conteneurs listés dans ce rapport, reproductible intégralement depuis le dépôt public. Les "
    "identifiants utilisés dans les scénarios d'attaque (mot de passe administrateur, identifiants de "
    "base de données) sont volontairement faibles à des fins de démonstration et documentés comme tels "
    "dans <font face='Courier'>SECURITY-NOTE.md</font> — ils n'ont de portée que dans ce labo."
))
story.append(PageBreak())

with open(os.path.join(ROOT, "report", "content_part2.py")) as f:
    exec(f.read())

doc = SimpleDocTemplate(
    OUT, pagesize=A4,
    topMargin=1.8 * cm, bottomMargin=1.8 * cm, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
    title="Infrastructure segmentée, VPN, IDS et durcissement CIS — Rapport",
    author="Mustapha Zouaoui",
)


def on_page(c: pdfcanvas.Canvas, d):
    c.saveState()
    c.setFont("Helvetica", 8)
    c.setFillColor(GREY)
    c.drawString(1.8 * cm, 1.2 * cm, "infra-segmentation-lab — rapport technique")
    c.drawRightString(A4[0] - 1.8 * cm, 1.2 * cm, f"Page {d.page}")
    c.restoreState()


doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print(f"wrote {OUT}")
