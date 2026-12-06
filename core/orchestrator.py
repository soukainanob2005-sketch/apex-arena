from datetime import datetime

from core.agent import Agent
from core.message import Message


class Orchestrator:
    def __init__(self):
        self.agents = {}   # nom de l'agent -> l'agent
        self.log = []      # journal de tous les messages échangés

    def register(self, agent: Agent):
        """Ajoute un agent à l'équipe."""
        self.agents[agent.name] = agent

    def send(self, message: Message) -> Message:
        """Livre un message à son destinataire et renvoie sa réponse."""
        if message.receiver not in self.agents:
            raise ValueError(f"Agent inconnu : {message.receiver}")

        self._record(message)                          # on note le message envoyé
        reply = self.agents[message.receiver].handle(message)
        self._record(reply)                            # on note la réponse
        return reply

    def _record(self, message: Message):
        """Ajoute une ligne au journal."""
        self.log.append({
            "time": datetime.now().strftime("%H:%M:%S"),
            "from": message.sender,
            "to": message.receiver,
            "content": message.content,
            "data": message.data,
        })

    def print_log(self):
        """Affiche le journal dans le terminal."""
        for entry in self.log:
            print(f"[{entry['time']}] {entry['from']} -> {entry['to']} : {entry['content']}")