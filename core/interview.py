from agents.expert_agent import ExpertAgent
from agents.hr_agent import HRAgent
from agents.judge_agent import JudgeAgent
from agents.observer_agent import ObserverAgent
from agents.recruiter_agent import RecruiterAgent
from core.message import Message
from core.orchestrator import Orchestrator


class Interview:
    def __init__(self, lang: str = "fr", scenario: str = "general", max_questions: int = 5,
                 extra_questions=None):
        self.max_questions = max_questions
        self.orch = Orchestrator()
        self.orch.register(RecruiterAgent("Recruteur", "pose les questions", lang, scenario,
                                          extra_questions=extra_questions))
        self.orch.register(ObserverAgent("Observer", "analyse la forme", lang))
        self.orch.register(ExpertAgent("Expert", "juge le fond", lang))
        self.orch.register(HRAgent("RH", "juge la structure", lang))
        self.orch.register(JudgeAgent("Juge", "arbitre"))

        self.history = []          # résultat de chaque réponse
        self.current = None        # question en cours
        self.next_action = "next"  # décidé par le Juge
        self.was_followup = False  # pour ne jamais enchaîner deux relances
        self.main_questions = 0    # les relances ne comptent pas

    def next_question(self):
        """Retourne la prochaine question, ou None si l'entretien est terminé."""
        followup_possible = self.next_action == "followup" and not self.was_followup
        if self.main_questions >= self.max_questions and not followup_possible:
            return None
        data = {}
        if self.next_action == "followup" and not self.was_followup:
            data = {"action": "followup"}
            self.was_followup = True
        else:
            self.was_followup = False
            if self.next_action == "harder":
                data = {"difficulty": "hard"}
            self.main_questions += 1

        reply = self.orch.send(Message("Candidat", "Recruteur", "", data))
        if reply.content == "FIN":
            return None
        self.current = reply
        return reply

    def answer(self, text: str) -> dict:
        """Fait évaluer la réponse par tout le jury."""
        q = self.current
        ctx = {"question": q.data["question"], "keywords": q.data["keywords"]}

        obs = self.orch.send(Message("Candidat", "Observer", text))
        exp = self.orch.send(Message("Candidat", "Expert", text, ctx))
        hr = self.orch.send(Message("Candidat", "RH", text, obs.data))
        verdict = self.orch.send(Message("Candidat", "Juge", "", {
            "expert_score": exp.data["score"], "hr_score": hr.data["score"],
        }))

        self.next_action = verdict.data["next_action"]

        result = {
            "question": q.data["question"],
            "answer": text,
            "observer": obs.data,
            "expert": {"says": exp.content, "thinks": exp.data["private"], "score": exp.data["score"]},
            "hr": {"says": hr.content, "thinks": hr.data["private"], "score": hr.data["score"]},
            "verdict": verdict.data,
        }
        self.history.append(result)
        return result