from core.agent import Agent
from core.message import Message


class JudgeAgent(Agent):
    def handle(self, message: Message) -> Message:
        e = message.data["expert_score"]
        h = message.data["hr_score"]

        final = round(0.6 * e + 0.4 * h, 1)       # le fond pèse plus que la forme
        disagreement = abs(e - h) >= 2             # le jury n'est pas d'accord

        if final >= 4:
            reaction, next_action = "nod", "harder"      # hoche la tête, question plus dure
        elif final <= 2.5:
            reaction, next_action = "frown", "followup"  # fronce, relance
        else:
            reaction, next_action = "neutral", "next"

        return Message(self.name, message.sender, f"Score final : {final}/5", {
            "final": final, "disagreement": disagreement,
            "reaction": reaction, "next_action": next_action,
        })