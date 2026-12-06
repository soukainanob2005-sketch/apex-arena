from core.llm import sans_question

GUIDE = {
    "fr": {
        "nod": "Réagis positivement en citant un détail précis de sa réponse.",
        "frown": "Fais remarquer poliment ce qui manque (un exemple vécu), sans être dur.",
        "neutral": "Accuse réception brièvement en reprenant un élément de sa réponse.",
    },
    "en": {
        "nod": "React positively by mentioning a specific detail from their answer.",
        "frown": "Politely point out what is missing (a real example), without being harsh.",
        "neutral": "Briefly acknowledge the answer by picking up one element from it.",
    },
}

SANS_EXEMPLE = {
    "fr": ("Cette question porte sur un fait ou une opinion (salaire, flexibilité, motivation, disponibilité...) : "
           "ne réclame NI exemple, NI résultat chiffré, NI expérience passée. Réagis simplement à ce qu'il a dit."),
    "en": ("This question is about a fact or an opinion (salary, flexibility, motivation, availability...): "
           "ask for NO example, NO measurable result and NO past experience. Simply react to what they said."),
}

DEBUTANT = {
    "fr": ("Le candidat est débutant et n'a pas d'expérience professionnelle : n'exige jamais de résultat chiffré "
           "ni d'expérience en poste. Accepte des exemples de cours, de projets scolaires, de stage, de bénévolat "
           "ou de vie personnelle. Sois encourageant."),
    "en": ("The candidate is a beginner with no professional experience: never demand a measurable result "
           "or work experience. Accept examples from studies, school projects, internships, volunteering "
           "or personal life. Be encouraging."),
}


def reagir(claire, texte, question, ton, indices="", demander_exemple=True, debutant=False):
    lang = claire.lang if claire.lang in GUIDE else "fr"
    ton_eff = ton if (demander_exemple or ton != "frown") else "neutral"
    parts = []
    if lang == "fr":
        parts.append("Le candidat vient de répondre à la question d'entretien. " + GUIDE["fr"].get(ton_eff, GUIDE["fr"]["neutral"]))
        parts.append("Réponds en une ou deux phrases, EN FRANÇAIS uniquement.")
        parts.append("Ne pose AUCUNE question et n'annonce aucune note : la question suivante sera posée juste après.")
    else:
        parts.append("The candidate has just answered the interview question. " + GUIDE["en"].get(ton_eff, GUIDE["en"]["neutral"]))
        parts.append("Reply in one or two sentences, in ENGLISH only, whatever language the notes below are in.")
        parts.append("Ask NO question and announce no score: the next question will be asked right after.")
    if not demander_exemple:
        parts.append(SANS_EXEMPLE[lang])
    if debutant:
        parts.append(DEBUTANT[lang])
    if indices and demander_exemple:
        parts.append(("Notes internes, à ne jamais citer mot pour mot : " if lang == "fr"
                      else "Internal notes, never quote them word for word: ") + indices)
    consigne = " ".join(parts)
    messages = [{"role": "system", "content": claire._contexte(question, consigne)}] + \
               claire.history + [{"role": "user", "content": texte}]
    rep = claire._appeler(messages, temperature=0.7)
    rep = sans_question(rep) if rep else None
    if rep:
        claire.note("user", texte)
        claire.note("assistant", rep)
    return rep or None