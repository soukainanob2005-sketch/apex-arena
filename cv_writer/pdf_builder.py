"""
pdf_builder.py
Role : CV PDF sobre, ATS-friendly : labels a gauche, contenu a droite,
traits noirs entre les sections. Essaie de tenir sur UNE page.
"""
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)
from reportlab.platypus.doctemplate import LayoutError

NOIR = colors.HexColor("#111111")
GRIS = colors.HexColor("#444444")

LARGEUR_UTILE = A4[0] - 4 * cm
LARGEUR_LABEL = 3.5 * cm
LARGEUR_CONTENU = LARGEUR_UTILE - LARGEUR_LABEL

# On essaie la taille normale, puis on reduit un peu jusqu'a 1 page
ECHELLES = [1.0, 0.95, 0.9, 0.86, 0.82, 0.78, 0.74, 0.7]

_REMPLACEMENTS = {
    "\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"',
    "\u2013": "-", "\u2014": "-", "\u2026": "...",
}


def _clean(texte):
    """Nettoie un texte pour les polices standard (caracteres latins)."""
    texte = str(texte or "")
    for ancien, nouveau in _REMPLACEMENTS.items():
        texte = texte.replace(ancien, nouveau)
    return texte.encode("cp1252", "replace").decode("cp1252")


def _s(texte):
    return escape(_clean(texte))


def _styles(k):
    txt = ParagraphStyle(
        "txt", fontName="Helvetica", fontSize=9.4 * k, leading=12.6 * k,
        textColor=NOIR,
    )
    return {
        "txt": txt,
        "nom": ParagraphStyle(
            "nom", fontName="Helvetica-Bold", fontSize=24 * k, leading=28 * k,
            textColor=NOIR,
        ),
        "titre": ParagraphStyle(
            "titre", fontName="Helvetica", fontSize=12 * k, leading=15.5 * k,
            textColor=NOIR,
        ),
        "label": ParagraphStyle(
            "label", fontName="Helvetica-Bold", fontSize=8.6 * k,
            leading=11 * k, textColor=NOIR,
        ),
        "poste": ParagraphStyle(
            "poste", fontName="Helvetica-Bold", fontSize=9.8 * k,
            leading=12.6 * k, textColor=NOIR,
        ),
        "meta": ParagraphStyle(
            "meta", fontName="Helvetica", fontSize=9 * k, leading=12 * k,
            textColor=GRIS, spaceAfter=1.5 * k,
        ),
        "puce": ParagraphStyle(
            "puce", parent=txt, leftIndent=12, bulletIndent=2,
            spaceAfter=1.2 * k,
        ),
    }


def _section(st, k, titre, contenu):
    """Une ligne : label a gauche, contenu a droite, trait noir au-dessus."""
    label = Paragraph(_s(titre.upper()), st["label"])
    table = Table(
        [[label, contenu]],
        colWidths=[LARGEUR_LABEL, LARGEUR_CONTENU],
        splitInRow=1,
    )
    table.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 1.1, NOIR),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 5 * k),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4 * k),
    ]))
    return table


def _join(*parts):
    return " | ".join(p for p in parts if p)


def _bloc(st, k, titre, meta="", points=None):
    bloc = [Paragraph(_s(titre), st["poste"])]
    if meta:
        bloc.append(Paragraph(_s(meta), st["meta"]))
    for point in points or []:
        if point:
            bloc.append(Paragraph(_s(point), st["puce"], bulletText="\u2022"))
    bloc.append(Spacer(1, 3 * k))
    return bloc


def _liste_puces(st, elements):
    return [
        Paragraph(_s(e), st["puce"], bulletText="\u2022") for e in elements if e
    ]


def _contact(st, contact):
    def ligne(*couples):
        return "   |   ".join(
            "<b>%s</b> : %s" % (nom, _s(val)) for nom, val in couples if val
        )

    l1 = ligne(("Tel", contact.get("telephone")), ("Email", contact.get("email")))
    l2 = ligne(("LinkedIn", contact.get("linkedin")),
               ("Adresse", contact.get("adresse")))
    lignes = [x for x in (l1, l2) if x]
    return [Paragraph("<br/>".join(lignes), st["txt"])] if lignes else None


def _contenu(data, k):
    st = _styles(k)

    # En-tete : nom a gauche, titre a droite
    entete = Table(
        [[Paragraph(_s(data.get("nom", "")).upper(), st["nom"]),
          Paragraph(_s(data.get("titre", "")), st["titre"])]],
        colWidths=[7 * cm, LARGEUR_UTILE - 7 * cm],
    )
    entete.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    el = [entete, Spacer(1, 10 * k)]

    contact = _contact(st, data.get("contact") or {})
    if contact:
        el.append(_section(st, k, "Contact", contact))

    if data.get("resume"):
        el.append(_section(st, k, "Profil",
                           [Paragraph(_s(data["resume"]), st["txt"])]))

    if data.get("experiences"):
        contenu = []
        for exp in data["experiences"]:
            meta = _join(exp.get("organisation"), exp.get("periode"))
            contenu += _bloc(st, k, exp.get("poste", ""), meta, exp.get("points"))
        el.append(_section(st, k, "Experience professionnelle", contenu))

    if data.get("competences"):
        texte = "  \u2022  ".join(data["competences"])
        el.append(_section(st, k, "Competences",
                           [Paragraph(_s(texte), st["txt"])]))

    if data.get("formation"):
        contenu = []
        for f in data["formation"]:
            meta = _join(f.get("etablissement"), f.get("periode"))
            contenu += _bloc(st, k, f.get("diplome", ""), meta)
        el.append(_section(st, k, "Formation", contenu))

    if data.get("certifications"):
        el.append(_section(st, k, "Certifications",
                           _liste_puces(st, data["certifications"])))

    if data.get("projets"):
        contenu = []
        for proj in data["projets"]:
            contenu += _bloc(st, k, proj.get("nom", ""), "", proj.get("points"))
        el.append(_section(st, k, "Projets academiques", contenu))

    if data.get("langues"):
        texte = "  \u2022  ".join(data["langues"])
        el.append(_section(st, k, "Langues",
                           [Paragraph(_s(texte), st["txt"])]))

    if data.get("centres_interet"):
        el.append(_section(st, k, "Centres d'interet",
                           _liste_puces(st, data["centres_interet"])))

    return el


def build_pdf(data, output_path):
    chemin = Path(output_path)
    chemin.parent.mkdir(parents=True, exist_ok=True)

    for k in ECHELLES:
        doc = SimpleDocTemplate(
            str(chemin), pagesize=A4,
            leftMargin=2 * cm, rightMargin=2 * cm,
            topMargin=1.5 * cm, bottomMargin=1.3 * cm,
            title=_s(data.get("nom", "CV")), author=_s(data.get("nom", "")),
        )
        try:
            doc.build(_contenu(data, k))
        except LayoutError:
            continue
        if doc.page <= 1:  # le CV tient sur une page : on s'arrete
            break
    return str(chemin)