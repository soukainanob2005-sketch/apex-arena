import random
import re


def _mots(texte):
    return re.findall(r"[\w']+", texte.lower())


# Pour chaque langue : (nom de l'intention, motif regex, réponses possibles, répéter la question ?)
INTENTIONS = {
    "fr": [
        ("salut",    r"\b(bonjour|salut|bonsoir|coucou|hello|hey)\b",
         ["Bonjour ! Content de vous entendre. Prenez votre temps.",
          "Bonjour à vous ! Ravi de vous retrouver."], False),
        ("attendre", r"\b(attends?|attendez|une seconde|un instant|deux secondes|une minute|laissez.moi|laisse.moi)\b",
         ["Pas de souci, prenez votre temps. Je vous écoute quand vous êtes prêt.",
          "Bien sûr, respirez, on n'est pas pressés."], False),
        ("repeter",  r"\b(r[ée]p[èe]te[rz]?|pardon|pas compris|pas entendu|encore une fois|redire)\b",
         ["Bien sûr, je répète.", "Pas de problème, je reprends."], True),
        ("merci",    r"\b(merci|thanks)\b",
         ["Je vous en prie.", "Avec plaisir."], False),
        ("cava",     r"(ça va|ca va|comment allez|comment vas)",
         ["Très bien, merci de demander ! Et vous, prêt pour la suite ?",
          "Ça va très bien, merci. On continue ?"], False),
        ("nesaitpas", r"(je ne sais pas|je sais pas|aucune id[ée]e|pas d'id[ée]e)",
         ["Pas de panique. Prenez un exemple simple, même petit, de votre parcours.",
          "Ce n'est pas grave. Essayez de me raconter une situation vécue, même courte."], True),
        ("ok",       r"^(d'accord|ok|oui|bon|très bien|bien|ah|hum|mmh|euh)[\s,.!]*$",
         ["Je vous écoute, allez-y.", "Très bien, quand vous voulez."], False),
        ("question_jury", r"^(?!.*\b(?:je|j'|mon|ma|mes)\b).*\b(?:tu|vous|votre|vos|ton|ta|tes|toi|t')",
         ["Bonne question, mais c'est surtout vous qu'on écoute aujourd'hui."], True),
        ("clarifier", r"(\?|^(quel|quelle|quels|quelles|pourquoi|comment|c'est.à.dire|lequel|laquelle)\b)",
         ["Bonne question. Je parle de votre expérience concrète, avec un exemple vécu.",
          "Disons que je cherche une situation réelle que vous avez vécue."], True),
    ],
    "en": [
        ("salut",    r"\b(hello|hi|hey|good morning|good evening)\b",
         ["Hello! Good to hear you. Take your time."], False),
        ("attendre", r"\b(wait|one second|one moment|hold on|give me a second|just a minute)\b",
         ["No problem, take your time. I am listening when you are ready."], False),
        ("repeter",  r"\b(repeat|pardon|sorry|didn't catch|did not understand|again)\b",
         ["Of course, let me repeat."], True),
        ("merci",    r"\b(thanks|thank you)\b",
         ["You are welcome."], False),
        ("cava",     r"(how are you|how is it going)",
         ["Very well, thank you! Ready to continue?"], False),
        ("nesaitpas", r"(i don't know|i do not know|no idea)",
         ["No panic. Take a simple example from your experience, even a small one."], True),
        ("ok",       r"^(ok|okay|yes|well|alright|um|uh|hmm)[\s,.!]*$",
         ["I am listening, go ahead."], False),
        ("question_jury", r"^(?!.*\b(?:i|i'm|my|me)\b).*\b(?:you|your)\b",
         ["Good question, but today we are mostly here to listen to you."], True),
        ("clarifier", r"(\?|^(what|which|why|how|do you mean)\b)",
         ["Good question. I mean a real situation you experienced."], True),
    ],
}

TROP_COURT = {
    "fr": ["Je n'ai pas bien saisi. Pouvez-vous développer un peu ?",
           "Désolé, c'était très bref. Racontez-moi en quelques phrases."],
    "en": ["I did not quite catch that. Could you say a bit more?",
           "Sorry, that was very brief. Tell me in a few sentences."],
}


def detect(texte, lang, question):
    """Renvoie None si c'est une vraie réponse à noter.
    Sinon renvoie {"intent", "say", "repeat"} : réaction de conversation, sans note."""
    mots = _mots(texte)
    if len(mots) > 10:               # long = vraie réponse, on la note
        return None
    propre = " ".join(mots)
    for nom, motif, reponses, repeter in INTENTIONS[lang]:
        if re.search(motif, texte.lower().strip()) or re.search(motif, propre):
            return {"intent": nom, "say": random.choice(reponses), "repeat": repeter}
    if len(mots) <= 3:               # trop court et sans intention connue
        return {"intent": "trop_court", "say": random.choice(TROP_COURT[lang]), "repeat": False}
    return None                       # 4 à 10 mots : réponse courte mais réelle, on la note


def _n(x):
    """Compte, que l'Observer ait donné un nombre ou une liste."""
    return len(x) if isinstance(x, (list, tuple, set, dict)) else (x or 0)


def remark(obs, lang):
    """Remarque sur CE que le candidat a dit (selon l'Observer). Peut renvoyer None."""
    if _n(obs.get("numbers")) > 0:
        return "Oh, des chiffres, j'apprécie." if lang == "fr" else "Oh, numbers, I appreciate that."
    if _n(obs.get("fillers")) >= 3:
        return "Respirez, vous avez le temps." if lang == "fr" else "Breathe, you have time."
    if _n(obs.get("power_words")) >= 2:
        return "Vous parlez d'action, c'est bien." if lang == "fr" else "You talk about action, that is good."
    return None