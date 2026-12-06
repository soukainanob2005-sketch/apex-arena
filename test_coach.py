from agents.coach_agent import CoachAgent
from agents.observer_agent import ObserverAgent
from core.message import Message

observer = ObserverAgent("Observer", "analyse la forme", lang="fr")
coach = CoachAgent("Coach", "donne des conseils", lang="fr")

reponses = [
    "Euh, du coup, je pense que, genre, j'ai fait un projet, du coup c'était bien, quoi.",
    "Lors de mon stage, mon rôle était d'analyser les ventes. J'ai automatisé le reporting "
    "et j'ai réduit le temps de traitement de 40 %, grâce à un script Python.",
]

for texte in reponses:
    obs = observer.handle(Message("Candidat", "Observer", texte))
    r = coach.handle(Message("Candidat", "Coach", texte, obs.data))
    print("\nRéponse :", texte[:50], "...")
    print("Coach   :", r.content)