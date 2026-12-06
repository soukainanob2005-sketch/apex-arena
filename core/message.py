from dataclasses import dataclass, field


@dataclass
class Message:
    sender: str                               # qui envoie
    receiver: str                             # qui reçoit
    content: str                              # le texte du message
    data: dict = field(default_factory=dict)  # infos en plus (score, label...)