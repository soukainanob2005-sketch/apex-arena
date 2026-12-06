from agents.observer_agent import ObserverAgent
from core.message import Message

reponses = {
    "fr": [
        "Euh, du coup, je pense que, genre, j'ai fait un projet, du coup c'était bien, quoi.",
        "Lors de mon stage, mon rôle était d'analyser les ventes. J'ai automatisé le reporting "
        "et j'ai réduit le temps de traitement de 40 %, grâce à un script Python.",
    ],
    "en": [
        "Well, I think, like, I did a project, you know, and it was, like, good I guess.",
        "During my internship, my role was to analyze sales. I built an automated report "
        "and I reduced processing time by 40%, thanks to a Python script.",
    ],
}

for lang, textes in reponses.items():
    agent = ObserverAgent("Observer", "analyse la forme", lang=lang)
    print(f"\n=== {lang.upper()} ===")
    for t in textes:
        r = agent.handle(Message("Candidat", "Observer", t))
        print(r.content)
        print("   STAR :", r.data["star"], "| chiffres :", r.data["numbers"])