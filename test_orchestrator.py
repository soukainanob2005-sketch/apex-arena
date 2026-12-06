from core.agent import Agent
from core.message import Message
from core.orchestrator import Orchestrator


class RecruiterAgent(Agent):
    def handle(self, message):
        return Message(
            sender=self.name,
            receiver=message.sender,
            content="Parlez-moi d'un projet dont vous êtes fier.",
        )


class JudgeAgent(Agent):
    def handle(self, message):
        answer = message.content
        score = 4 if len(answer.split()) >= 8 else 2   # règle simple : réponse longue = meilleur score
        return Message(
            sender=self.name,
            receiver=message.sender,
            content=f"Score : {score}/5",
            data={"score": score},
        )


orchestrator = Orchestrator()
orchestrator.register(RecruiterAgent("Recruteur", "pose les questions"))
orchestrator.register(JudgeAgent("Juge", "évalue les réponses"))

# 1. On demande une question au Recruteur
question = orchestrator.send(Message("Candidat", "Recruteur", "Je suis prêt"))
print("QUESTION :", question.content)

# 2. Le candidat répond, le Juge évalue
reponse = "J'ai développé une application web avec mon équipe pendant trois mois"
verdict = orchestrator.send(Message("Candidat", "Juge", reponse))
print("VERDICT :", verdict.content)

# 3. Le journal complet
print("\n--- JOURNAL DES AGENTS ---")
orchestrator.print_log()