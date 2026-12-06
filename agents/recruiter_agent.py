from pathlib import Path

import pandas as pd

from core.agent import Agent
from core.message import Message

QUESTIONS_DIR = Path(__file__).resolve().parent.parent / "data" / "questions"

# Niveaux de difficulté (FR et EN) -> rang
RANG = {"easy": 0, "facile": 0, "medium": 1, "moyen": 1, "hard": 2, "difficile": 2}

# Colonnes attendues dans la banque de questions
COLONNES = ["id", "scenario", "question", "followup", "keywords", "category", "difficulty"]

# Questions qui n'ont pas leur place au milieu de l'entretien (présentation et clôture)
EXCLUES = (
    r"(?:présent\w*[- ]vous|vous présenter|votre présentation|parlez-moi de (?:vous|votre parcours)|"
    r"parlez de vous|tell me about yourself|introduce yourself|about yourself|"
    r"des questions à (?:nous|me|vous) poser|avez-vous des questions|"
    r"any questions (?:for|to) (?:us|me)|do you have (?:any )?questions|questions for (?:us|me))"
)


def _extra_en_tableau(extra_questions, lang):
    """Transforme la liste de questions générées (ex. depuis l'offre) en tableau pandas."""
    lignes = []
    for q in extra_questions or []:
        mots = q.get("keywords", "")
        if isinstance(mots, (list, tuple)):
            mots = ";".join(str(m) for m in mots)
        suite = q.get("followup") or (
            "Pouvez-vous développer avec un exemple concret ?" if lang == "fr"
            else "Can you elaborate with a concrete example?"
        )
        lignes.append({
            "id": int(q["id"]),
            "scenario": q.get("scenario", "offre"),
            "question": q["question"],
            "followup": suite,
            "keywords": mots,
            "category": q.get("category", "technique"),
            "difficulty": q.get("difficulty", "medium"),
        })
    return pd.DataFrame(lignes, columns=COLONNES)


class RecruiterAgent(Agent):
    def __init__(self, name: str, role: str, lang: str = "fr", scenario: str = "general",
                 total: int = 6, extra_questions=None):
        super().__init__(name, role)
        self.lang = lang
        self.total = max(1, total)    # nombre de questions principales prévues (pour la montée en difficulté)
        bank = pd.read_csv(QUESTIONS_DIR / f"questions_{lang}.csv", encoding="utf-8")
        # Questions générales + celles du scénario choisi
        bank = bank[bank["scenario"].isin(["general", scenario])]
        # Questions générées à partir de l'offre (id >= 1000) : ajoutées à la banque
        extra = _extra_en_tableau(extra_questions, lang)
        if not extra.empty:
            bank = pd.concat([bank, extra], ignore_index=True)
        self.bank = bank
        self.asked = []       # ids des questions déjà posées
        self.last_id = None   # dernière question posée (pour la relance)

    def _niveau_cible(self):
        """0 = facile, 1 = moyen, 2 = difficile, selon l'avancement de l'entretien."""
        return min(2, len(self.asked) * 3 // self.total)

    def _au_niveau(self, pool):
        """Garde les questions du niveau visé, ou du niveau le plus proche s'il n'y en a plus."""
        rangs = pool["difficulty"].astype(str).str.lower().map(RANG)
        if rangs.isna().all():                       # libellés inconnus : on ne filtre pas
            return pool
        ecart = (rangs - self._niveau_cible()).abs()
        return pool[ecart == ecart.min()]

    def handle(self, message: Message) -> Message:
        action = message.data.get("action", "question")

        # Relance : on creuse la dernière question
        if action == "followup":
            row = self.bank[self.bank["id"] == self.last_id].iloc[0]
            return self._reply(message, row["followup"], row)

        # Nouvelle question : on évite celles déjà posées, les présentations et les clôtures
        pool = self.bank[~self.bank["id"].isin(self.asked)]
        pool = pool[~pool["question"].str.contains(EXCLUES, case=False, regex=True, na=False)]

        # Entretien adaptatif : une difficulté demandée passe avant la progression automatique
        difficulty = message.data.get("difficulty")
        if difficulty:
            filtered = pool[pool["difficulty"] == difficulty]
            if not filtered.empty:
                pool = filtered
        elif not pool.empty:
            pool = self._au_niveau(pool)

        if pool.empty:
            return Message(self.name, message.sender, "FIN", {})

        row = pool.sample(1).iloc[0]
        self.asked.append(int(row["id"]))
        self.last_id = int(row["id"])
        return self._reply(message, row["question"], row)

    def _reply(self, message, content, row):
        return Message(self.name, message.sender, content, {
            "question": content,
            "keywords": str(row["keywords"]).split(";"),   # "a;b;c" -> ["a","b","c"]
            "category": row["category"],
            "difficulty": row["difficulty"],
        })