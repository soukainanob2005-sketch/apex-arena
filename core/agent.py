from core.message import Message


class Agent:
    def __init__(self, name: str, role: str):
        self.name = name   # ex : "Recruteur"
        self.role = role   # ex : "pose les questions"

    def handle(self, message: Message) -> Message:
        raise NotImplementedError("Chaque agent doit redéfinir handle()")