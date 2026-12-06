import json
import os
import urllib.request

cle = os.environ.get("GROQ_API_KEY")
if not cle:
    raise SystemExit("La variable GROQ_API_KEY n'est pas définie dans cette fenêtre PowerShell.")

requete = urllib.request.Request(
    "https://api.groq.com/openai/v1/models",
    headers={"Authorization": "Bearer " + cle, "User-Agent": "ApexArena/1.0"},
)

with urllib.request.urlopen(requete, timeout=30) as reponse:
    donnees = json.loads(reponse.read().decode("utf-8"))

for m in donnees["data"]:
    print(m["id"])