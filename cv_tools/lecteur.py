"""Lecteur : lit un CV ou une offre (PDF, Word, image, texte collé) et la découpe en sections."""
import re
import shutil
import unicodedata
from pathlib import Path

# ---------- Titres de sections reconnus (FR et EN) ----------
CV_TITRES = {
    "profil": ["profil", "resume", "a propos", "summary", "profile", "objectif", "about me"],
    "experience": ["experience", "experiences", "experience professionnelle",
                   "experiences professionnelles", "parcours professionnel",
                   "work experience", "professional experience", "employment", "stages"],
    "formation": ["formation", "formations", "education", "etudes", "parcours academique", "diplomes"],
    "competences": ["competences", "competences techniques", "skills", "technical skills",
                    "hard skills", "soft skills", "outils", "technologies"],
    "projets": ["projets", "projects", "realisations", "projets personnels"],
    "langues": ["langues", "languages"],
    "certifications": ["certifications", "certificats", "certificates", "formations complementaires"],
    "loisirs": ["loisirs", "centres d interet", "interets", "hobbies", "interests", "activites"],
}

OFFRE_TITRES = {
    "missions": ["missions", "vos missions", "mission", "responsabilites", "vos responsabilites",
                 "responsibilities", "what you will do", "le poste", "description du poste",
                 "job description"],
    "profil": ["profil", "profil recherche", "votre profil", "qualifications", "requirements",
               "requis", "vous etes", "what we are looking for", "competences requises",
               "competences", "skills"],
    "avantages": ["avantages", "nous offrons", "ce que nous offrons", "we offer", "benefits"],
    "entreprise": ["entreprise", "a propos", "about us", "qui sommes nous", "societe"],
}

EXT_IMAGES = {".png", ".jpg", ".jpeg", ".jfif", ".webp", ".bmp"}
CHEMINS_TESSERACT = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]


def _norm(texte: str) -> str:
    """Minuscules, sans accents, sans ponctuation (pour comparer les titres)."""
    texte = unicodedata.normalize("NFD", texte.lower())
    texte = "".join(c for c in texte if unicodedata.category(c) != "Mn")
    texte = re.sub(r"[^a-z0-9 ]", " ", texte)
    return " ".join(texte.split())


def nettoyer(texte: str) -> str:
    """Nettoie le texte brut : retours à la ligne, espaces insécables, lignes vides en trop."""
    texte = texte.replace("\r", "\n").replace("\u00a0", " ").replace("\t", " ")
    texte = re.sub(r"[ ]{2,}", " ", texte)
    texte = re.sub(r"\n{3,}", "\n\n", texte)
    return texte.strip()


# ---------- Lecture de fichiers ----------
def lire_pdf(chemin: Path) -> str:
    from pypdf import PdfReader
    lecteur = PdfReader(str(chemin))
    pages = [(page.extract_text() or "") for page in lecteur.pages]
    texte = "\n".join(pages).strip()
    if len(texte) < 30:
        raise ValueError("Ce PDF ne contient pas de texte lisible (scan ou image). "
                         "Envoyez-le en image (PNG ou JPG), ou collez le texte.")
    return texte


def lire_docx(chemin: Path) -> str:
    from docx import Document
    doc = Document(str(chemin))
    lignes = [p.text for p in doc.paragraphs]
    # Certains CV mettent le texte dans des tableaux
    for tableau in doc.tables:
        for ligne in tableau.rows:
            for cellule in ligne.cells:
                lignes.append(cellule.text)
    texte = "\n".join(lignes).strip()
    if not texte:
        raise ValueError("Ce fichier Word est vide.")
    return texte


def lire_image(chemin: Path) -> str:
    """Lit le texte d'une image (photo ou capture d'un CV) avec Tesseract, en local."""
    try:
        import pytesseract
        from PIL import Image, ImageOps
    except ImportError:
        raise ValueError("La lecture d'images n'est pas installée. Collez le texte du CV à la place.")

    exe = shutil.which("tesseract") or next((c for c in CHEMINS_TESSERACT if Path(c).exists()), None)
    if not exe:
        raise ValueError("L'outil de lecture d'images (Tesseract) n'est pas installé sur ce serveur. "
                         "Collez le texte du CV à la place.")
    pytesseract.pytesseract.tesseract_cmd = exe

    img = ImageOps.exif_transpose(Image.open(str(chemin))).convert("L")
    if img.width < 1500:                         # agrandir les petites images : meilleure lecture
        ratio = 1500 / img.width
        img = img.resize((1500, int(img.height * ratio)))
    try:
        texte = pytesseract.image_to_string(img, lang="fra+eng")
    except pytesseract.TesseractError:           # langue française non installée : anglais seul
        texte = pytesseract.image_to_string(img)

    if len(texte.strip()) < 30:
        raise ValueError("Impossible de lire du texte dans cette image (trop floue ou trop petite). "
                         "Essayez une image plus nette, un PDF, ou collez le texte.")
    return texte


def lire_fichier(chemin) -> str:
    """Lit un fichier .pdf, .docx, .txt ou une image, et retourne son texte nettoyé."""
    chemin = Path(chemin)
    if not chemin.exists():
        raise FileNotFoundError(f"Fichier introuvable : {chemin}")
    ext = chemin.suffix.lower()
    if ext == ".pdf":
        texte = lire_pdf(chemin)
    elif ext == ".docx":
        texte = lire_docx(chemin)
    elif ext == ".txt":
        texte = chemin.read_text(encoding="utf-8", errors="ignore")
    elif ext in EXT_IMAGES:
        texte = lire_image(chemin)
    else:
        raise ValueError(f"Format non pris en charge : {ext} (utilisez PDF, DOCX, TXT ou une image PNG/JPG)")
    return nettoyer(texte)


def lire_source(texte=None, chemin=None) -> str:
    """Prend soit du texte collé, soit un chemin de fichier."""
    if texte and texte.strip():
        return nettoyer(texte)
    if chemin:
        return lire_fichier(chemin)
    raise ValueError("Aucun texte ni fichier fourni.")


# ---------- Découpage en sections ----------
def _decouper(texte: str, titres: dict) -> dict:
    sections = {"en_tete": []}
    courante = "en_tete"
    for ligne in texte.split("\n"):
        n = _norm(ligne)
        trouve = None
        if n and len(ligne.strip()) <= 40:
            for nom, liste in titres.items():
                for t in liste:
                    if n == t or (n.startswith(t + " ") and len(n.split()) <= 4):
                        trouve = nom
                        break
                if trouve:
                    break
        if trouve:
            courante = trouve
            sections.setdefault(courante, [])
        else:
            sections[courante].append(ligne)
    resultat = {}
    for nom, lignes in sections.items():
        contenu = "\n".join(lignes).strip()
        if contenu:
            resultat[nom] = contenu
    return resultat


def extraire_contact(texte: str) -> dict:
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", texte)
    tel = re.search(r"(?:\+|00)?\d[\d .\-]{7,}\d", texte)
    return {
        "email": email.group(0) if email else "",
        "telephone": tel.group(0).strip() if tel else "",
    }


def decouper_cv(texte: str) -> dict:
    """Retourne {'contact': {...}, 'sections': {nom: texte}, 'texte': texte complet}."""
    texte = nettoyer(texte)
    return {
        "contact": extraire_contact(texte),
        "sections": _decouper(texte, CV_TITRES),
        "texte": texte,
    }


def decouper_offre(texte: str) -> dict:
    """Retourne {'titre': ..., 'sections': {nom: texte}, 'texte': texte complet}."""
    texte = nettoyer(texte)
    premiere = next((l.strip() for l in texte.split("\n") if l.strip()), "")
    return {
        "titre": premiere[:120],
        "sections": _decouper(texte, OFFRE_TITRES),
        "texte": texte,
    }