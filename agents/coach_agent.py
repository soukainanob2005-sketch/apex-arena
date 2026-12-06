from core.agent import Agent
from core.message import Message

TEXTES = {
    "fr": {
        "star": {
            "situation": "Plante le décor : quand, où, dans quel contexte ?",
            "task": "Dis quel était ton rôle ou ton objectif.",
            "action": "Explique ce que TU as fait, étape par étape.",
            "result": "Termine par le résultat (même simple, sans chiffre).",
        },
        "fillers": "Tu as dit « {w} ». Fais une courte pause au lieu d'un mot de remplissage.",
        "hedges": "Tu utilises beaucoup « {w} ». Affirme plus : dis ce que tu as fait.",
        "short": "Ta réponse est courte. Ajoute un exemple vécu.",
        "good": "Bien : tu as montré des actions concrètes.",
        "ok": "Ta réponse est déjà bien structurée, continue ainsi.",
        "title": "Conseils du coach",
    },
    "en": {
        "star": {
            "situation": "Set the scene: when, where, what context?",
            "task": "Say what your role or goal was.",
            "action": "Explain what YOU did, step by step.",
            "result": "End with the result (even a simple one, no number needed).",
        },
        "fillers": "You said \"{w}\". Pause briefly instead of using a filler word.",
        "hedges": "You use \"{w}\" a lot. Be more assertive: say what you did.",
        "short": "Your answer is short. Add a real example.",
        "good": "Good: you showed concrete actions.",
        "ok": "Your answer is already well structured, keep it up.",
        "title": "Coach tips",
    },
}


class CoachAgent(Agent):
    """Donne des conseils à partir de l'analyse de l'Observer.
    Il ne rédige jamais la réponse à la place du candidat."""

    def __init__(self, name: str, role: str, lang: str = "fr"):
        super().__init__(name, role)
        self.lang = lang

    def handle(self, message: Message) -> Message:
        obs = message.data
        t = TEXTES[self.lang]
        tips = []

        if obs.get("words", 99) < 15:
            tips.append(t["short"])
        if obs.get("fillers"):
            tips.append(t["fillers"].format(w=obs["fillers"][0]))
        if len(obs.get("hedges", [])) >= 2:
            tips.append(t["hedges"].format(w=obs["hedges"][0]))
        for lettre, present in obs.get("star", {}).items():
            if not present:
                tips.append(t["star"][lettre])

        strength = t["good"] if obs.get("power_words") else ""
        tips = tips[:3]                      # max 3 conseils : lisible
        if not tips:
            tips = [t["ok"]]

        resume = " ".join(([strength] if strength else []) + tips)
        return Message(self.name, message.sender, resume,
                       {"tips": tips, "strength": strength})
    