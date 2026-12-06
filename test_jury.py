from agents.expert_agent import ExpertAgent
from agents.hr_agent import HRAgent
from agents.judge_agent import JudgeAgent
from agents.observer_agent import ObserverAgent
from core.message import Message
from core.orchestrator import Orchestrator

CASES = {
    "fr": {
        "question": "Parlez-moi d'un projet technique dont vous êtes fier.",
        "keywords": ["projet", "technologie", "rôle", "problème", "résultat"],
        "answers": [
            "Euh, du coup, je pense que, genre, j'ai fait un projet, du coup c'était bien, quoi.",
            "Lors de mon stage, mon rôle était d'analyser les ventes. J'ai automatisé le reporting "
            "avec une technologie Python et j'ai réduit le temps de traitement de 40 %, grâce à un "
            "script. Le problème principal était la qualité des données, et le résultat final a "
            "convaincu toute l'équipe.",
        ],
    },
    "en": {
        "question": "Tell me about a technical project you are proud of.",
        "keywords": ["project", "technology", "role", "problem", "result"],
        "answers": [
            "Well, I think, like, I did a project, you know, and it was, like, good I guess.",
            "During my internship, my role was to analyze sales. I built an automated report "
            "using Python technology and I reduced processing time by 40%, thanks to a script. "
            "The main problem was data quality, and the final result convinced the whole team.",
        ],
    },
}

for lang, case in CASES.items():
    orch = Orchestrator()
    orch.register(ObserverAgent("Observer", "analyse la forme", lang=lang))
    orch.register(ExpertAgent("Expert", "juge le fond", lang=lang))
    orch.register(HRAgent("RH", "juge la structure", lang=lang))
    orch.register(JudgeAgent("Juge", "arbitre"))
    print(f"\n{'=' * 60}\n{lang.upper()} : {case['question']}")

    for answer in case["answers"]:
        obs = orch.send(Message("Candidat", "Observer", answer))
        exp = orch.send(Message("Candidat", "Expert", answer,
                                {"question": case["question"], "keywords": case["keywords"]}))
        hr = orch.send(Message("Candidat", "RH", answer, obs.data))
        verdict = orch.send(Message("Candidat", "Juge", "", {
            "expert_score": exp.data["score"], "hr_score": hr.data["score"],
        }))

        print(f"\n--- Réponse : {answer[:50]}...")
        print(f"[DIT]    Expert : {exp.content}")
        print(f"[PENSE]  Expert : {exp.data['private']}")
        print(f"[DIT]    RH     : {hr.content}")
        print(f"[PENSE]  RH     : {hr.data['private']}")
        print(f"[JUGE]   {verdict.content} | réaction : {verdict.data['reaction']} "
              f"| suite : {verdict.data['next_action']} "
              f"| désaccord : {verdict.data['disagreement']}")
        print(f"[SURNOM] {obs.data['nickname']}")

print("\nMessages échangés dans le dernier entretien :", len(orch.log))