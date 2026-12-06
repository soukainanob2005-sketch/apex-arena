from core.interview import Interview

lang = input("Langue (fr/en) : ").strip() or "fr"
scenario = input("Scénario (general/tech/banque/callcenter) : ").strip() or "general"

interview = Interview(lang=lang, scenario=scenario, max_questions=3)

while True:
    q = interview.next_question()
    if q is None:
        break

    print(f"\n{'=' * 60}")
    print(f"RECRUTEUR : {q.content}   [{q.data['difficulty']}]")
    answer = input("VOUS : ")
    r = interview.answer(answer)

    print(f"\n  Expert ({r['expert']['score']}/5) dit    : {r['expert']['says']}")
    print(f"  Expert pense  : {r['expert']['thinks']}")
    print(f"  RH ({r['hr']['score']}/5) dit        : {r['hr']['says']}")
    print(f"  RH pense      : {r['hr']['thinks']}")
    print(f"  JUGE : {r['verdict']['final']}/5 | {r['verdict']['reaction']} "
          f"| suite : {r['verdict']['next_action']}")
    print(f"  Surnom du moment : {r['observer']['nickname']}")

print(f"\n{'=' * 60}\nFIN DE L'ENTRETIEN")
scores = [r["verdict"]["final"] for r in interview.history]
print(f"Moyenne : {sum(scores) / len(scores):.1f}/5 sur {len(scores)} réponses")