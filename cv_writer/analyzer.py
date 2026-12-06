"""
analyzer.py
Role : comparer le CV et l'offre d'emploi (competences) SANS inventer.
On cherche seulement des mots-cles connus dans les deux textes.
"""
import re
import unicodedata

# Liste simple de competences connues (tu peux l'agrandir plus tard)
KNOWN_SKILLS = [
    "python", "java", "javascript", "typescript", "react", "react.js",
    "node.js", "express.js", "html", "css", "sql", "mysql", "postgresql",
    "mongodb", "oracle", "flask", "django", "git", "github", "docker",
    "linux", "api", "rest", "machine learning", "deep learning",
    "tensorflow", "pandas", "numpy", "scikit-learn", "power bi",
    "excel", "c++", "php", "laravel", "angular", "vue", "figma",
    "agile", "scrum", "anglais", "francais", "arabe",
]


def _sans_accents(texte):
    """Minuscules et sans accents : 'Français' devient 'francais'."""
    texte = unicodedata.normalize("NFKD", texte.lower())
    return "".join(c for c in texte if not unicodedata.combining(c))


def _contains(text, skill):
    """Vrai si 'skill' apparait comme mot entier dans 'text'."""
    pattern = r"(?<![a-z0-9+#])" + re.escape(skill) + r"(?![a-z0-9+#])"
    return re.search(pattern, _sans_accents(text)) is not None


def find_skills(text):
    """Retourne la liste des competences connues trouvees dans un texte."""
    return [s for s in KNOWN_SKILLS if _contains(text, s)]


def compare_cv_offer(cv_text, offer_text):
    """Compare le CV et l'offre. Retourne un dictionnaire."""
    cv_skills = find_skills(cv_text)
    offer_skills = find_skills(offer_text)

    matched = [s for s in offer_skills if s in cv_skills]
    missing = [s for s in offer_skills if s not in cv_skills]

    score = round(100 * len(matched) / len(offer_skills)) if offer_skills else 0

    return {
        "cv_skills": cv_skills,
        "offer_skills": offer_skills,
        "matched": matched,
        "missing": missing,
        "score": score,
    }