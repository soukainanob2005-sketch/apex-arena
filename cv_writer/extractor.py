"""
extractor.py
Role : lire le texte d'un CV (PDF) et d'une offre d'emploi (texte ou .txt).
"""
from pathlib import Path

from pypdf import PdfReader


def clean_text(text):
    """Enlève les lignes vides et les espaces inutiles."""
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def extract_text_from_pdf(pdf_path):
    """Retourne le texte d'un CV au format PDF."""
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {pdf_path}")
    if path.suffix.lower() != ".pdf":
        raise ValueError("Le CV doit etre un fichier PDF.")

    reader = PdfReader(str(path))
    pages = [(page.extract_text() or "") for page in reader.pages]
    text = clean_text("\n".join(pages))

    if not text:
        raise ValueError(
            "Aucun texte trouve : le PDF est peut-etre une image scannee."
        )
    return text


def read_job_offer(source):
    """
    'source' peut etre :
      - le texte de l'offre directement
      - le chemin d'un fichier .txt
    """
    text = source
    try:
        path = Path(source)
        if len(source) < 260 and path.suffix.lower() == ".txt" and path.exists():
            text = path.read_text(encoding="utf-8")
    except OSError:
        pass  # ce n'est pas un chemin : on garde le texte tel quel

    text = clean_text(text)
    if not text:
        raise ValueError("L'offre d'emploi est vide.")
    return text