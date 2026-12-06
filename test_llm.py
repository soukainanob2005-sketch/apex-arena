import json
import os
import time
import urllib.request

cle = os.environ.get("GROQ_API_KEY")
if not cle:
    raise SystemExit("La variable GROQ_API_KEY n'est pas définie dans cette fenêtre PowerShell.")

MODELES = ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"]

QUESTIONS = [
    "Bonjour, comment tu t'appelles ?",
    "Tu travailles ici depuis longtemps ?",
]


def demander(modele, question):
    corps = {
        "model": modele,
        "max_tokens": 600,   # les modèles qui "réfléchissent" ont besoin de marge
        "messages": [
            {"role": "system", "content": "Tu es Claire, recruteuse chaleureuse dans un entretien d'embauche. Réponds en une ou deux phrases, en français, sans mise en forme."},
            {"role": "user", "content": question},
        ],
    }
    if "gpt-oss" in modele:
        corps["reasoning_effort"] = "low"   # réfléchit moins, donc répond plus vite

    requete = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(corps).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + cle,
            "User-Agent": "ApexArena/1.0",
        },
    )
    debut = time.time()
    try:
        with urllib.request.urlopen(requete, timeout=40) as reponse:
            donnees = json.loads(reponse.read().decode("utf-8"))
        texte = (donnees["choices"][0]["message"].get("content") or "").strip()
        return texte or "(réponse vide)", time.time() - debut
    except urllib.error.HTTPError as e:
        return "ERREUR HTTP %s : %s" % (e.code, e.read().decode("utf-8")[:200]), time.time() - debut
    except Exception as e:
        return "ERREUR : %s" % e, time.time() - debut


for modele in MODELES:
    print("=== " + modele + " ===")
    for q in QUESTIONS:
        texte, duree = demander(modele, q)
        print("Q : " + q)
        print("R : " + texte)
        print("(%.1f s)" % duree)
    print()