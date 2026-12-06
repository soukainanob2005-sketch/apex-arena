from core.agent import Agent
from core.message import Message

STAR_NAMES = {
    "fr": {"situation": "situation", "task": "mission",
           "action": "action", "result": "résultat"},
    "en": {"situation": "situation", "task": "task",
           "action": "action", "result": "result"},
}

PHRASES = {
    "fr": {
        "high": ("Merci, c'était très clair et convaincant.",
                 "Réponse bien structurée, il inspire confiance."),
        "mid":  ("Merci, j'ai bien compris votre point de vue.",
                 "Structure fragile. Il manque : {missing}."),
        "low":  ("Merci d'avoir pris le temps de répondre.",
                 "Réponse décousue et peu rassurante. Il manque : {missing}."),
    },
    "en": {
        "high": ("Thank you, that was very clear and convincing.",
                 "Well structured, he inspires confidence."),
        "mid":  ("Thank you, I understood your point of view.",
                 "Fragile structure. Missing: {missing}."),
        "low":  ("Thank you for taking the time to answer.",
                 "Disjointed and not reassuring. Missing: {missing}."),
    },
}


class HRAgent(Agent):
    def __init__(self, name: str, role: str, lang: str = "fr"):
        super().__init__(name, role)
        self.lang = lang

    def handle(self, message: Message) -> Message:
        obs = message.data          # résultat de l'Observer
        star = obs.get("star", {})
        names = STAR_NAMES[self.lang]
        missing = [names[k] for k, present in star.items() if not present]

        score = 1 + sum(star.values())          # 1 à 5 selon les lettres STAR
        if obs.get("confidence", 50) < 40:
            score -= 1
        score = max(1, min(5, score))

        tier = "high" if score >= 4 else "low" if score <= 2 else "mid"
        public, private = PHRASES[self.lang][tier]
        private = private.format(missing=", ".join(missing) or "-")

        return Message(self.name, message.sender, public, {
            "score": score, "missing_star": missing, "private": private,
        })