from core.agent import Agent
from core.message import Message


class EchoAgent(Agent):
    def handle(self, message):
        return Message(
            sender=self.name,
            receiver=message.sender,
            content=f"J'ai reçu : {message.content}",
        )


agent = EchoAgent("Recruteur", "pose les questions")
msg = Message("Orchestrateur", "Recruteur", "Bonjour")
print(agent.handle(msg))