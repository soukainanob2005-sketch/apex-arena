"""
docx_builder.py
Role : CV DOCX sobre, meme style que le PDF : labels a gauche,
contenu a droite, traits noirs entre les sections.
Ne rajoute aucune information : il met seulement en forme les donnees recues.
"""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

NOIR = RGBColor(0x11, 0x11, 0x11)
GRIS = RGBColor(0x44, 0x44, 0x44)
POLICE = "Arial"

LARGEUR_UTILE = Cm(17)
LARGEUR_LABEL = Cm(3.5)
LARGEUR_CONTENU = Cm(13.5)

# Regroupement des competences DEJA presentes (rien n'est ajoute)
CATEGORIES = [
    ("Langages", {"python", "javascript", "c", "c++", "java", "typescript",
                  "php", "c#", "html", "css"}),
    ("Web / Frameworks", {"react", "react.js", "node.js", "express.js",
                          "flask", "django", "angular", "vue.js", "spring"}),
    ("Bases de donnees", {"sql", "mysql", "oracle", "mongodb", "postgresql",
                          "sqlite"}),
    ("Outils", {"git", "github", "linux", "docker", "microsoft office",
                "vs code", "postman"}),
    ("Methodes", {"analyse des besoins", "conception logicielle",
                  "gestion de projet", "agile", "scrum", "uml"}),
]


def _police(run, taille, gras=False, couleur=NOIR):
    run.font.name = POLICE
    run._element.rPr.rFonts.set(qn("w:eastAsia"), POLICE)
    run.font.size = Pt(taille)
    run.bold = gras
    run.font.color.rgb = couleur


def _bordure_haut(cell, epaisseur=8):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    haut = OxmlElement("w:top")
    haut.set(qn("w:val"), "single")
    haut.set(qn("w:sz"), str(epaisseur))
    haut.set(qn("w:space"), "0")
    haut.set(qn("w:color"), "111111")
    borders.append(haut)
    tc_pr.append(borders)


def _marges(cell, haut=90, bas=70):
    tc_pr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for nom, val in (("top", haut), ("left", 0), ("bottom", bas), ("right", 0)):
        el = OxmlElement("w:" + nom)
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tc_pr.append(mar)


def _para(cell):
    """Premier paragraphe vide de la cellule, sinon un nouveau."""
    if len(cell.paragraphs) == 1 and not cell.paragraphs[0].runs:
        p = cell.paragraphs[0]
    else:
        p = cell.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(1.5)
    return p


def _texte(cell, texte, taille=9.5, gras=False, couleur=NOIR):
    p = _para(cell)
    _police(p.add_run(texte), taille, gras, couleur)
    return p


def _puce(cell, texte):
    p = _para(cell)
    p.paragraph_format.left_indent = Cm(0.45)
    p.paragraph_format.first_line_indent = Cm(-0.35)
    _police(p.add_run("\u2022  " + texte), 9.5)


def _section(doc, titre):
    """Cree une ligne [label | contenu] avec un trait noir au-dessus."""
    table = doc.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    largeurs = (LARGEUR_LABEL, LARGEUR_CONTENU)
    for i, col in enumerate(table.columns):
        col.width = largeurs[i]
    label, contenu = table.rows[0].cells
    for cell, larg in zip((label, contenu), largeurs):
        cell.width = larg
        _bordure_haut(cell)
        _marges(cell)
    _texte(label, titre.upper(), taille=8.6, gras=True)
    return contenu


def _bloc(cell, titre, meta="", points=None):
    _texte(cell, titre, taille=10, gras=True)
    if meta:
        _texte(cell, meta, taille=9, couleur=GRIS)
    for point in points or []:
        if point:
            _puce(cell, point)
    _para(cell).paragraph_format.space_after = Pt(2)


def _join(*parts):
    return " | ".join(p for p in parts if p)


def _competences_par_categorie(competences):
    """Accepte une liste (regroupee ici) ou un dict deja categorise."""
    if isinstance(competences, dict):
        return [(cat, list(vals)) for cat, vals in competences.items() if vals]
    groupes = {nom: [] for nom, _ in CATEGORIES}
    groupes["Autres"] = []
    for comp in competences:
        if not comp:
            continue
        cle = comp.strip().lower()
        for nom, ensemble in CATEGORIES:
            if cle in ensemble:
                groupes[nom].append(comp)
                break
        else:
            groupes["Autres"].append(comp)
    return [(nom, vals) for nom, vals in groupes.items() if vals]


def _entete(doc, data):
    table = doc.add_table(rows=1, cols=2)
    table.autofit = False
    largeurs = (Cm(8), Cm(9))
    for i, col in enumerate(table.columns):
        col.width = largeurs[i]
    gauche, droite = table.rows[0].cells
    gauche.width, droite.width = largeurs
    _marges(gauche, 0, 80)
    _marges(droite, 0, 80)
    _texte(gauche, (data.get("nom") or "").upper(), taille=22, gras=True)
    if data.get("titre"):
        _texte(droite, data["titre"], taille=11.5)


def _contact(cell, contact):
    def ligne(*couples):
        p = _para(cell)
        premier = True
        for nom, val in couples:
            if not val:
                continue
            if not premier:
                _police(p.add_run("   |   "), 9.5)
            _police(p.add_run(nom + " : "), 9.5, gras=True)
            _police(p.add_run(str(val)), 9.5)
            premier = False

    ligne(("Tel", contact.get("telephone")), ("Email", contact.get("email")))
    ligne(("LinkedIn", contact.get("linkedin")),
          ("Adresse", contact.get("adresse")))


def build_docx(data, output_path):
    doc = Document()
    for section in doc.sections:
        section.page_width, section.page_height = Cm(21), Cm(29.7)
        section.left_margin = section.right_margin = Cm(2)
        section.top_margin = Cm(1.5)
        section.bottom_margin = Cm(1.3)

    normal = doc.styles["Normal"]
    normal.font.name = POLICE
    normal.font.size = Pt(9.5)
    normal.paragraph_format.space_after = Pt(0)

    _entete(doc, data)

    contact = data.get("contact") or {}
    if any(contact.values()):
        _contact(_section(doc, "Contact"), contact)

    if data.get("resume"):
        _texte(_section(doc, "Profil"), data["resume"])

    if data.get("experiences"):
        cell = _section(doc, "Expérience professionnelle")
        for exp in data["experiences"]:
            _bloc(cell, exp.get("poste", ""),
                  _join(exp.get("organisation"), exp.get("periode")),
                  exp.get("points"))

    if data.get("competences"):
        cell = _section(doc, "Compétences")
        for cat, vals in _competences_par_categorie(data["competences"]):
            p = _para(cell)
            _police(p.add_run(cat + " : "), 9.5, gras=True)
            _police(p.add_run(", ".join(vals)), 9.5)

    if data.get("formation"):
        cell = _section(doc, "Formation")
        for f in data["formation"]:
            _bloc(cell, f.get("diplome", ""),
                  _join(f.get("etablissement"), f.get("periode")))

    if data.get("certifications"):
        cell = _section(doc, "Certifications")
        for c in data["certifications"]:
            if c:
                _puce(cell, c)

    if data.get("projets"):
        cell = _section(doc, "Projets académiques")
        for proj in data["projets"]:
            _bloc(cell, proj.get("nom", ""), "", proj.get("points"))

    if data.get("langues"):
        _texte(_section(doc, "Langues"), "  \u2022  ".join(data["langues"]))

    if data.get("centres_interet"):
        cell = _section(doc, "Centres d'intérêt")
        for c in data["centres_interet"]:
            if c:
                _puce(cell, c)

    chemin = Path(output_path)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(chemin))
    return str(chemin)