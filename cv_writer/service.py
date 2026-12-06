"""
service.py
Role : point d'entree unique du Redacteur CV, pour server.py.
Soukaina appelle seulement analyser_cv() et generer_cv().
"""
import tempfile
import uuid
from pathlib import Path

from cv_writer.analyzer import compare_cv_offer
from cv_writer.docx_builder import build_docx
from cv_writer.extractor import extract_text_from_pdf, read_job_offer
from cv_writer.pdf_builder import build_pdf
from cv_writer.rewriter import rewrite_cv


def _lire(chemin_cv_pdf, texte_offre):
    """Lit le CV (PDF) et l'offre (texte) comme le fait le test."""
    cv_text = extract_text_from_pdf(str(chemin_cv_pdf))
    with tempfile.TemporaryDirectory() as dossier:
        fichier = Path(dossier) / "offre.txt"
        fichier.write_text(texte_offre, encoding="utf-8")
        offer_text = read_job_offer(str(fichier))
    return cv_text, offer_text


def analyser_cv(chemin_cv_pdf, texte_offre):
    """Renvoie {"matched": [...], "missing": [...], "score": 90}."""
    cv_text, offer_text = _lire(chemin_cv_pdf, texte_offre)
    return compare_cv_offer(cv_text, offer_text)


def generer_cv(chemin_cv_pdf, texte_offre, format_sortie="pdf",
               dossier_sortie="output"):
    """
    Genere le CV adapte. format_sortie : "pdf" ou "docx".
    Renvoie {"fichier": chemin, "avertissements": [...], "analyse": {...}}
    """
    format_sortie = (format_sortie or "pdf").lower()
    if format_sortie not in ("pdf", "docx"):
        raise ValueError("format doit etre 'pdf' ou 'docx'")

    cv_text, offer_text = _lire(chemin_cv_pdf, texte_offre)
    analyse = compare_cv_offer(cv_text, offer_text)
    data, avertissements = rewrite_cv(cv_text, offer_text, analyse)

    nom = "cv_adapte_%s.%s" % (uuid.uuid4().hex[:8], format_sortie)
    sortie = str(Path(dossier_sortie) / nom)
    if format_sortie == "pdf":
        fichier = build_pdf(data, sortie)
    else:
        fichier = build_docx(data, sortie)

    return {
        "fichier": fichier,
        "avertissements": list(avertissements or []),
        "analyse": analyse,
    }