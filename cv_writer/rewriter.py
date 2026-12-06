"""
rewriter.py
Role : reecrire le CV pour l'offre, format ATS, SANS inventer.
Utilise Groq via urllib (comme core/llm.py) sans modifier ce fichier.
"""
import json
import os
import re
import unicodedata
import urllib.request

URL = "https://api.groq.com/openai/v1/chat/completions"
MODELES = ["openai/gpt-oss-20b", "qwen/qwen3.8-27b"]

# Majuscules correctes pour l'affichage des competences
CASSE = {
    "python": "Python", "javascript": "JavaScript", "typescript": "TypeScript",
    "react": "React", "reactjs": "React.js", "nodejs": "Node.js",
    "expressjs": "Express.js", "html": "HTML", "css": "CSS", "sql": "SQL",
    "mysql": "MySQL", "postgresql": "PostgreSQL", "mongodb": "MongoDB",
    "oracle": "Oracle", "flask": "Flask", "django": "Django", "git": "Git",
    "github": "GitHub", "docker": "Docker", "linux": "Linux", "java": "Java",
    "j2ee": "J2EE", "c": "C", "c++": "C++", "php": "PHP", "laravel": "Laravel",
    "angular": "Angular", "vue": "Vue.js", "api": "API", "rest": "REST",
    "tensorflow": "TensorFlow", "pandas": "Pandas", "numpy": "NumPy",
    "excel": "Excel", "figma": "Figma", "agile": "Agile", "scrum": "Scrum",
    "microsoftoffice": "Microsoft Office", "anglais": "Anglais",
    "francais": "Français", "arabe": "Arabe",
}

SYSTEM_PROMPT = """Tu es un expert en redaction de CV et en ATS.
REGLES ABSOLUES (jamais d'invention) :
1. Utilise UNIQUEMENT les informations presentes dans le CV original.
2. N'invente JAMAIS d'experience, de diplome, de competence, de date,
   de chiffre, de pourcentage, d'entreprise ni d'information personnelle.
3. Ajoute un mot-cle de l'offre SEULEMENT s'il est deja prouve dans le CV.

QUALITE ATTENDUE :
- "titre" : un titre professionnel court, aligne sur l'offre, uniquement
  s'il est appuye par le CV.
- "resume" : 3 phrases percutantes, adaptees a l'offre, basees sur le CV.
- "competences_categories" : regroupe TOUTES les competences du CV par
  categories, en reprenant les categories du CV si elles existent
  (ex : Langages de programmation, Developpement Web, Bases de donnees,
  Systemes et Outils, Methodes). Mets en premier les competences demandees
  par l'offre. N'ajoute AUCUNE competence absente du CV.
- "experiences" : chaque point commence par un verbe d'action au passe
  (Developpe, Concu, Implemente, Optimise...). Reformule les points du CV
  sans rien ajouter. Maximum 5 points.
- "projets" : si le CV donne seulement le nom et les technologies d'un
  projet, fais UN SEUL point court qui reprend le nom et les technologies
  (ex : "Application developpee avec JavaScript, Node.js, Express.js et MySQL").
  N'ajoute JAMAIS de fonctionnalite, de methode ni de technologie absente.
- "formation" : conserve diplome, etablissement, periode, et ajoute en
  "details" les lignes listees dans le CV pour ce diplome (ou []).
- "certifications", "centres_interet" et "langues" : recopie-les TELS QUELS
  depuis le CV, sans reformuler. Pour les langues, garde le niveau
  (ex : "Francais (B2)").
- Conserve TOUS les projets, formations et coordonnees du CV.
- Garde la meme langue que le CV. Si le CV est au feminin
  (ex : etudiante), utilise le feminin (ex : developpeuse).
- Si une information manque, laisse la valeur vide ("" ou []).

Reponds UNIQUEMENT avec un objet JSON valide, sans texte autour, avec
exactement cette structure :
{
  "nom": "",
  "titre": "",
  "contact": {"email": "", "telephone": "", "linkedin": "", "adresse": ""},
  "resume": "",
  "competences_categories": [{"categorie": "", "items": [""]}],
  "experiences": [{"poste": "", "organisation": "", "periode": "", "points": [""]}],
  "projets": [{"nom": "", "points": [""]}],
  "formation": [{"diplome": "", "etablissement": "", "periode": "", "details": [""]}],
  "certifications": [""],
  "langues": [""],
  "centres_interet": [""]
}"""


def _appeler_groq(messages):
    cle = os.environ.get("GROQ_API_KEY")
    if not cle:
        raise RuntimeError(
            "GROQ_API_KEY absente : fais d'abord $env:GROQ_API_KEY = \"...\" "
            "dans CE terminal."
        )
    derniere_erreur = None
    for modele in MODELES:
        corps = {
            "model": modele,
            "messages": messages,
            "max_tokens": 4500,
            "temperature": 0.3,
        }
        if "gpt-oss" in modele:
            corps["reasoning_effort"] = "low"
        requete = urllib.request.Request(
            URL,
            data=json.dumps(corps).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + cle,
                "User-Agent": "Mozilla/5.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(requete, timeout=120) as rep:
                data = json.loads(rep.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
        except Exception as e:  # on n'affiche jamais la cle
            derniere_erreur = e
            print("[rewriter] %s a echoue : %s" % (modele, e))
    raise RuntimeError("Tous les modeles ont echoue : %s" % derniere_erreur)


def _extraire_json(texte):
    texte = re.sub(r"<think>.*?</think>", "", texte, flags=re.DOTALL)
    debut, fin = texte.find("{"), texte.rfind("}")
    if debut == -1 or fin == -1:
        raise ValueError("Reponse IA sans JSON : " + texte[:200])
    return json.loads(texte[debut:fin + 1])


def _norm(s):
    """Minuscules, sans accents, sans espaces ni ponctuation."""
    s = unicodedata.normalize("NFKD", str(s).lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9+#]", "", s)


def _mot_entier(mot, texte):
    """Vrai si 'mot' apparait comme mot entier (pour les noms courts)."""
    motif = r"(?<![A-Za-z0-9+#])" + re.escape(mot) + r"(?![A-Za-z0-9+#])"
    return re.search(motif, texte, flags=re.IGNORECASE) is not None


def _dans_cv(item, cv_text, cv_norm):
    cle = _norm(item)
    if not cle:
        return False
    if len(cle) <= 2:
        return _mot_entier(str(item).strip(), cv_text)
    return cle in cv_norm


def _filtrer_liste(liste, cv_text, cv_norm, nom, avertissements):
    """Garde seulement les elements presents dans le CV original."""
    garde = []
    for item in liste or []:
        if _dans_cv(item, cv_text, cv_norm):
            garde.append(item)
        else:
            avertissements.append("%s retire (absent du CV) : %s" % (nom, item))
    return garde


def _verifier(data, cv_text):
    """Anti-invention : retire ce qui n'existe pas dans le CV original."""
    cv_norm = _norm(cv_text)
    avertissements = []

    contact = data.get("contact") or {}
    for cle in ("email", "telephone", "linkedin", "adresse"):
        valeur = contact.get(cle, "") or ""
        if valeur and _norm(valeur) not in cv_norm:
            avertissements.append("Contact retire (absent du CV) : " + cle)
            contact[cle] = ""
    data["contact"] = contact

    # Competences par categories (+ liste a plat pour le DOCX)
    categories = data.get("competences_categories") or []
    if not categories and data.get("competences"):
        categories = [{"categorie": "Competences", "items": data["competences"]}]
    propres, a_plat, vus = [], [], set()
    for cat in categories:
        items = []
        for comp in cat.get("items") or []:
            cle = _norm(comp)
            if not cle or cle in vus:
                continue
            if _dans_cv(comp, cv_text, cv_norm):
                affiche = CASSE.get(cle, comp)
                items.append(affiche)
                a_plat.append(affiche)
                vus.add(cle)
            else:
                avertissements.append(
                    "Competence retiree (absente du CV) : %s" % comp
                )
        if items:
            propres.append({"categorie": cat.get("categorie", ""), "items": items})
    data["competences_categories"] = propres
    data["competences"] = a_plat

    data["certifications"] = _filtrer_liste(
        data.get("certifications"), cv_text, cv_norm, "Certification", avertissements)
    data["centres_interet"] = _filtrer_liste(
        data.get("centres_interet"), cv_text, cv_norm, "Centre d'interet", avertissements)

    # Chiffres : a verifier (pas de chiffre invente)
    sortie = json.dumps(data, ensure_ascii=False)
    for nombre in set(re.findall(r"\d[\d.,%]*\d|\d", sortie)):
        if len(nombre) >= 2 and nombre not in cv_text:
            avertissements.append("Chiffre a verifier (absent du CV) : " + nombre)

    return data, avertissements


def rewrite_cv(cv_text, offer_text, comparison=None):
    """Retourne (donnees_cv, avertissements)."""
    infos = ""
    if comparison:
        infos = (
            "Competences de l'offre deja prouvees dans le CV (a mettre en premier) : %s\n"
            "Competences de l'offre ABSENTES du CV (NE PAS les ajouter) : %s\n\n"
            % (", ".join(comparison["matched"]), ", ".join(comparison["missing"]))
        )
    user_prompt = (
        infos
        + "=== CV ORIGINAL ===\n" + cv_text[:8000]
        + "\n\n=== OFFRE D'EMPLOI ===\n" + offer_text[:4000]
    )
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
    brut = _appeler_groq(messages)
    data = _extraire_json(brut)
    return _verifier(data, cv_text)