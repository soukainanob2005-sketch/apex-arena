from core.agent import Agent
from core.message import Message
from ml.predict import classify_answer

PHRASES = {
    "fr": {
        "high": ("Très bonne réponse, claire et précise.",
                 "Il maîtrise vraiment le sujet. Points couverts : {found}."),
        "mid":  ("Merci, c'est intéressant.",
                 "Correct mais incomplet. Il manque : {missing}."),
        "low":  ("Merci pour votre réponse.",
                 "Très superficiel. Rien sur : {missing}."),
    },
    "en": {
        "high": ("Very good answer, clear and precise.",
                 "He really knows the topic. Covered: {found}."),
        "mid":  ("Thank you, that's interesting.",
                 "Correct but incomplete. Missing: {missing}."),
        "low":  ("Thank you for your answer.",
                 "Very superficial. Nothing about: {missing}."),
    },
}


class ExpertAgent(Agent):
    def __init__(self, name: str, role: str, lang: str = "fr"):
        super().__init__(name, role)
        self.lang = lang

    def handle(self, message: Message) -> Message:
        answer = message.content
        question = message.data.get("question", "")
        keywords = message.data.get("keywords", [])

        # 1. Couverture des mots-clés attendus
        low = answer.lower()
        found = [k for k in keywords if k in low]
        missing = [k for k in keywords if k not in low]
        coverage = len(found) / len(keywords) if keywords else 0

        # 2. Avis du classifieur ML
        ml = classify_answer(question, answer)

        # 3. Score de 1 à 5
        score = 1 + round(coverage * 3) + (1 if ml["label"] == "bon" else 0)
        score = max(1, min(5, score))

        tier = "high" if score >= 4 else "low" if score <= 2 else "mid"
        public, private = PHRASES[self.lang][tier]
        private = private.format(found=", ".join(found) or "-",
                                 missing=", ".join(missing) or "-")

        return Message(self.name, message.sender, public, {
            "score": score, "label": ml["label"], "found": found,
            "missing": missing, "private": private,
        })