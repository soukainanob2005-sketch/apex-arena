from core.interview import Interview

iv = Interview(lang="fr", scenario="tech", max_questions=3)

# 1. Le Recruteur pose une première question
q = iv.next_question()
print("QUESTION :", q.content, f"[{q.data['difficulty']}]")

# 2. On fixe les mots-clés pour que le test soit toujours identique
q.data["keywords"] = ["projet", "technologie", "rôle", "problème", "résultat"]

# 3. Réponse forte
reponse = (
    "Lors de mon stage, mon rôle était d'analyser les ventes. J'ai automatisé le "
    "reporting avec une technologie Python et j'ai réduit le temps de traitement "
    "de 40 %, grâce à un script. Le problème principal était la qualité des "
    "données, et le résultat final a convaincu toute l'équipe."
)
r = iv.answer(reponse)
v = r["verdict"]
print(f"JUGE : {v['final']}/5 | réaction : {v['reaction']} | suite : {v['next_action']}")

# 4. La question suivante doit être difficile
q2 = iv.next_question()
print("QUESTION SUIVANTE :", q2.content, f"[{q2.data['difficulty']}]")