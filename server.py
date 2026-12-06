import re

from flask import Flask, jsonify, request, send_from_directory
from core.interview import Interview
from core.llm import Claire
from core.reaction import reagir
from core.smalltalk import detect, remark

app = Flask(__name__, static_folder="avatar", static_url_path="/avatar")

from core.tts import tts_bp
app.register_blueprint(tts_bp)

etat = {"interview": None, "lang": "fr", "claire": None, "posees": set(), "lignes": [],
        "premiere": "", "debutant": False, "phase": "intro", "essais_intro": 0}
SANS_LLM = {"repeter", "attendre", "ok"}
NB_QUESTIONS = 6
MOTS_MAX_AIGUILLAGE = 40      # au-delà, c'est forcément une vraie réponse
MOTS_COURT = 12               # en dessous, l'aiguillage peut décider seul
MOTS_PRESENTATION = 8         # en dessous, ce n'est pas une présentation (sauf "je m'appelle...")
ESSAIS_INTRO_MAX = 2          # après 2 messages trop courts, on accepte quand même

# Seules ces catégories justifient de demander un exemple vécu
CATEGORIES_EXEMPLE = {"comportement", "behavioral", "behaviour", "behavior"}

# L'entretien commence par une présentation (non notée) : on saute les questions du CSV qui la redoublent
PRESENTATION_RE = re.compile(
    r"(présent\w*[- ]vous|vous présenter|votre présentation|parlez-moi de (vous|votre parcours)|parlez de vous|"
    r"tell me about yourself|introduce yourself|about yourself|walk me through your (background|resume|cv))",
    re.IGNORECASE)

# Questions de clôture : jamais posées au milieu de l'entretien (sinon il reste bloqué dessus)
CLOTURE_RE = re.compile(
    r"(des questions à (nous|me|vous) poser|avez-vous des questions|"
    r"any questions (for|to) (us|me)|do you have (any )?questions|questions for (us|me))",
    re.IGNORECASE)

# Le candidat dit qu'on lui a déjà posé la question
DEJA_RE = re.compile(
    r"(déjà (posé|demandé)|deja pose|m'as (déjà )?(posé|demandé)|même question|deux fois la même|"
    r"already asked|same question|asked me (that|this)( already)?)", re.IGNORECASE)

# Début d'une vraie présentation
NOM_RE = re.compile(r"(je m'appelle|moi c'est|my name is|my name's)", re.IGNORECASE)

INTRO = {
    "fr": "Pour commencer, présentez-vous en quelques mots.",
    "en": "To start, please introduce yourself in a few words.",
}
INVITE = {
    "fr": "Je vous écoute, prenez votre temps.",
    "en": "I am listening, take your time.",
}
CONSIGNE_INTRO = {
    "fr": ("Le candidat vient de se présenter. Réagis chaleureusement en une ou deux phrases en reprenant un détail "
           "de sa présentation. Ne pose aucune question, ne juge pas, n'annonce aucune note, n'invente rien."),
    "en": ("The candidate has just introduced themselves. React warmly in one or two sentences by picking up one detail "
           "from their introduction. Ask no question, do not judge, announce no score, invent nothing."),
}
FALLBACK_INTRO = {"fr": "Merci pour cette présentation.", "en": "Thank you for that introduction."}

CONSIGNE_DEJA = {
    "fr": ("Le candidat dit que tu lui as déjà posé cette question, ou une question trop proche. "
           "Excuse-toi en une phrase, reconnais simplement que c'était redondant, SANS inventer de raison "
           "et sans prétendre l'avoir fait exprès, puis dis que tu passes à la suite. Ne pose aucune question."),
    "en": ("The candidate says you already asked this question, or one too close to it. "
           "Apologize in one sentence, simply acknowledge it was redundant, WITHOUT inventing a reason "
           "and without claiming it was on purpose, then say you are moving on. Ask no question."),
}
FALLBACK_DEJA = {
    "fr": "Vous avez raison, excusez-moi pour cette redondance. Passons à la suite.",
    "en": "You are right, my apologies for the repetition. Let us move on.",
}

MARQUEURS = re.compile(
    r"\?|\b(attend\w*|aide\w*|stress\w*|répét\w*|repet\w*|pardon|deux fois|2 fois|compris|comprends|"
    r"tu me|vous me|tu|toi|t'ai|peux-tu|pouvez-vous|wait|help|repeat|twice|sorry|understand)\b",
    re.IGNORECASE)

# Le candidat veut passer la question
PASSER_RE = re.compile(
    r"(passer\s+(la|cette|à la)\s+(question|suite|suivante)|question suivante|"
    r"je (ne )?(peux|veux) pas répondre|aucune idée|skip|pass (this|the) question|next question)",
    re.IGNORECASE)

# Le candidat dit qu'il se sent mal (détecté même au milieu d'un long message)
DETRESSE_RE = re.compile(
    r"(je me sens mal|je ne me sens pas bien|malaise|panique|angoiss\w*|j'ai (très )?peur|envie de pleurer|"
    r"i feel (sick|bad|unwell)|panic)", re.IGNORECASE)

CONSIGNE_DETRESSE = {
    "fr": ("Le candidat dit qu'il se sent mal. Rassure-le avec douceur en une ou deux phrases, dis qu'il peut "
           "prendre un moment, respirer, ou passer la question s'il le souhaite. Ne le note pas, ne le juge pas, "
           "ne pose aucune question."),
    "en": ("The candidate says they feel unwell. Reassure them gently in one or two sentences, say they can take a "
           "moment, breathe, or skip the question if they wish. Do not score or judge them, ask no question."),
}
FALLBACK_DETRESSE = {
    "fr": "Pas de souci, prenez un moment, respirez. Vous pouvez aussi passer cette question si vous préférez.",
    "en": "No worries, take a moment and breathe. You can also skip this question if you prefer.",
}

CONSIGNE_PASSER = {
    "fr": ("Le candidat souhaite passer cette question. Accepte-le simplement en une phrase, sans insister, "
           "sans demander d'exemple et sans le juger, puis dis que tu passes à la suite. Ne pose aucune question."),
    "en": ("The candidate wants to skip this question. Simply accept in one sentence, without insisting, "
           "without asking for an example and without judging, then say you are moving on. Ask no question."),
}
FALLBACK_PASSER = {
    "fr": "Pas de problème, passons à la suite.",
    "en": "No problem, let us move on.",
}


def a_router(texte, mots):
    """Faut-il demander à l'aiguillage si ce message est une réponse ou une discussion ?"""
    if mots <= MOTS_COURT:
        return True
    if mots <= MOTS_MAX_AIGUILLAGE:
        return bool(MARQUEURS.search(texte))
    fin = " ".join(texte.split()[-25:])                 # message long : une question en fin de message compte
    return "?" in fin


def est_presentation(texte, mots):
    """Une vraie présentation : assez longue, ou qui commence par 'je m'appelle / my name is'."""
    return mots >= MOTS_PRESENTATION or bool(NOM_RE.search(texte))


DEBUTANT_RE = re.compile(
    r"\b(jamais travaill\w*|pas (encore |déjà )?travaill\w*( avant| auparavant| dans (un|une) entreprise)|"
    r"première fois|premier (emploi|travail|poste)|(sans|aucune) exp[ée]rience|d[ée]butant\w*|"
    r"never worked|first (job|time)|no (work )?experience|beginner)\b", re.IGNORECASE)

RELANCE_DEBUTANT = {
    "fr": "Vous pouvez prendre un exemple de vos études, d'un projet ou d'une expérience personnelle. Que s'est-il passé, concrètement ?",
    "en": "You can use an example from your studies, a project or a personal experience. What happened, concretely?",
}

CONSIGNE_HISTORIQUE = {
    "fr": ("Les questions d'entretien qui apparaissent dans la conversation ont été posées par toi. "
           "Si le candidat te reproche une répétition, excuse-toi simplement, sans inventer de raison. "
           "ne dis jamais qu'une question n'a pas été posée. "
           "Ne promets jamais de changer l'ordre ou le contenu des questions : l'entretien suit son déroulé. "
           "Tu ne sais rien de l'entreprise : n'invente jamais de fait à son sujet, dis simplement que "
           "l'entretien porte sur le candidat. "
           "Ne rédige jamais de réponse toute faite : si le candidat demande un exemple de réponse, donne seulement "
           "la structure en deux ou trois points, sans phrase prête à dire."),
    "en": ("The interview questions that appear in the conversation were asked by you. "
           "If the candidate complains about a repetition, simply apologize, without inventing a reason. "
           "Never say a question was not asked. "
           "Never promise to change the order or content of the questions: the interview follows its course. "
           "You know nothing about the company: never invent facts about it, simply say the interview is about the "
           "candidate. "
           "Never write a ready-made answer: if the candidate asks for a sample answer, give only the structure in "
           "two or three points, with no sentence ready to say."),
}


def question_vers_dict(q):
    if q is None:
        return None
    return {"text": q.content, "category": q.data.get("category"), "difficulty": q.data.get("difficulty")}


def question_suivante(itw):
    """Demande la question suivante en sautant les doublons, les présentations et les clôtures."""
    q = None
    for _ in range(12):
        q = itw.next_question()
        if q is None:
            return None
        if itw.was_followup:                      # une relance n'est jamais sautée
            categorie_q = (q.data.get("category") or "").lower()
            if etat["debutant"] and categorie_q in CATEGORIES_EXEMPLE:   # exemple vécu : comportement seulement
                q.content = RELANCE_DEBUTANT.get(etat["lang"], RELANCE_DEBUTANT["fr"])
            etat["posees"].add(q.content)
            return q
        if (q.content in etat["posees"] or PRESENTATION_RE.search(q.content)
                or CLOTURE_RE.search(q.content)):
            itw.main_questions -= 1               # saut : ne compte pas dans les questions principales
            continue
        etat["posees"].add(q.content)
        return q
    return q


def signaler_debutant(texte):
    if not etat["debutant"] and DEBUTANT_RE.search(texte or ""):
        etat["debutant"] = True
        if etat["claire"]:
            etat["claire"].debutant = True


def calculer(obs, expert, hr):
    """Pourcentages par critère. Ce sont des heuristiques (à dire dans le rapport)."""
    star = obs.get("star") or {}
    etoiles = {k: bool(star.get(k)) for k in ("situation", "task", "action", "result")}
    taux = float(obs.get("filler_rate") or 0)          # tics pour 100 mots
    crit = {
        "contenu": round(expert / 5 * 100),
        "structure": round(hr / 5 * 100),
        "confiance": round(float(obs.get("confidence") or 0)),
        "star": round(sum(etoiles.values()) / 4 * 100),
        "fluidite": round(max(0, 100 - 10 * taux)),
    }
    return crit, etoiles


@app.route("/ping")
def ping():
    return jsonify({"message": "ApexArena serveur OK"})


@app.route("/")
def accueil():
    return send_from_directory("avatar", "entretien.html")


@app.route("/start", methods=["POST"])
def start():
    donnees = request.get_json(force=True)
    lang = donnees.get("lang", "fr")
    etat["lang"] = lang
    etat["posees"], etat["lignes"], etat["debutant"], etat["phase"] = set(), [], False, "intro"
    etat["essais_intro"] = 0
    etat["interview"] = Interview(lang=lang, scenario=donnees.get("scenario", "general"),
                                  max_questions=NB_QUESTIONS)
    etat["claire"] = Claire(lang)
    etat["claire"].note("assistant", "Avant de commencer, comment s'est passé votre trajet ?"
                        if lang == "fr" else "Before we start, how was your trip here?")
    q = question_suivante(etat["interview"])            # première vraie question : gardée en réserve
    etat["premiere"] = q.content if q else ""
    return jsonify({"question": {"text": INTRO[lang], "category": "presentation", "difficulty": "easy"},
                    "total": NB_QUESTIONS})


@app.route("/smalltalk", methods=["POST"])
def smalltalk():
    """Discussion d'accueil : Thomas répond, sans question et sans note."""
    texte = request.get_json(force=True).get("text", "")
    lang, claire = etat["lang"], etat["claire"]
    signaler_debutant(texte)
    consigne = ("Réponds brièvement et naturellement au candidat, sans poser aucune question."
                if lang == "fr" else "Answer briefly and naturally, with no question.")
    dit = claire.reply(texte, "", consigne) if claire else None
    if not dit:
        dit = "Très bien, merci. Alors on commence." if lang == "fr" else "Great, thank you. Let us begin."
    if claire:
        claire.note("assistant", INTRO[lang])             # Thomas se souvient d'avoir demandé la présentation
    return jsonify({"say": dit})


@app.route("/answer", methods=["POST"])
def answer():
    itw = etat["interview"]
    if itw is None or itw.current is None:
        return jsonify({"error": "Aucun entretien en cours"}), 400
    texte = request.get_json(force=True).get("text", "")
    claire = etat["claire"]
    lang = etat["lang"]
    mots = len(texte.split())
    signaler_debutant(texte)

    # --- Le candidat se sent mal : on rassure, on ne note pas, on ne redemande pas ---
    if DETRESSE_RE.search(texte):
        q_courante = INTRO[lang] if etat["phase"] == "intro" else itw.current.content
        dit = claire.reply(texte, q_courante, CONSIGNE_DETRESSE[lang]) if claire else None
        return jsonify({"intent": "detresse", "say": dit or FALLBACK_DETRESSE[lang],
                        "repeat": False, "question": q_courante})

    # --- Présentation : non notée, puis la première vraie question ---
    if etat["phase"] == "intro":
        q_intro = INTRO[lang]
        conv = detect(texte, lang, q_intro)
        if conv:                                           # "attends", "répète", question, trop court...
            if claire and conv["intent"] not in SANS_LLM:
                dit = claire.reply(texte, q_intro, CONSIGNE_HISTORIQUE[lang])
                if dit:
                    conv["say"] = dit
            if claire and conv["repeat"]:
                claire.note("assistant", q_intro)
            return jsonify({"intent": conv["intent"], "say": conv["say"],
                            "repeat": conv["repeat"], "question": q_intro})
        # Pas détecté par les règles : l'aiguillage vérifie que c'est bien une présentation
        if claire and a_router(texte, mots):
            r = claire.route(texte, q_intro)
            if r and not r["est_reponse"]:
                if r["redemander"]:
                    claire.note("assistant", q_intro)
                return jsonify({"intent": "discussion", "say": r["say"],
                                "repeat": r["redemander"], "question": q_intro})
        # Message trop court pour être une présentation ("je peux vous le dire...") : on attend la vraie
        if not est_presentation(texte, mots) and etat["essais_intro"] < ESSAIS_INTRO_MAX:
            etat["essais_intro"] += 1
            return jsonify({"intent": "attente_intro", "say": INVITE[lang],
                            "repeat": False, "question": q_intro})
        etat["phase"] = "questions"
        dit = claire.reply(texte, q_intro, CONSIGNE_INTRO[lang]) if claire else None
        if claire:
            claire.note("assistant", etat["premiere"])
        return jsonify({"intent": "intro", "say": dit or FALLBACK_INTRO[lang],
                        "repeat": True, "question": etat["premiere"]})

    question = itw.current.content
    categorie = (itw.current.data.get("category") or "").lower()

    # --- "Je peux passer la question ?" : accepté sans insister, non noté ---
    if mots <= 25 and PASSER_RE.search(texte):
        dit = claire.reply(texte, question, CONSIGNE_PASSER[lang]) if claire else None
        suivante = question_suivante(itw)
        if claire and suivante:
            claire.note("assistant", suivante.content)
        return jsonify({"intent": "passer", "say": dit or FALLBACK_PASSER[lang],
                        "repeat": suivante is not None,
                        "question": suivante.content if suivante else question})

    # --- "Tu m'as déjà posé cette question" : excuses sincères, puis on passe à la suivante ---
    if mots <= 30 and DEJA_RE.search(texte):
        dit = claire.reply(texte, question, CONSIGNE_DEJA[lang]) if claire else None
        if not itw.was_followup:
            itw.main_questions -= 1                        # la question sautée ne compte pas
        suivante = question_suivante(itw)
        if claire and suivante:
            claire.note("assistant", suivante.content)
        return jsonify({"intent": "deja", "say": dit or FALLBACK_DEJA[lang],
                        "repeat": suivante is not None,
                        "question": suivante.content if suivante else question})

    # 1) Discussion libre (pas de note) : règles d'abord, puis aiguillage par le LLM
    conv = detect(texte, lang, question)
    if conv and conv["intent"] not in SANS_LLM and claire:
        dit = claire.reply(texte, question, CONSIGNE_HISTORIQUE[lang])
        if dit:
            conv["say"] = dit
    elif not conv and claire and a_router(texte, mots):
        r = claire.route(texte, question)
        if r and not r["est_reponse"]:
            conv = {"intent": "discussion", "say": r["say"], "repeat": r["redemander"]}
    if conv:
        if claire and conv["repeat"]:
            claire.note("assistant", question)             # la question est reposée : Thomas s'en souvient
        return jsonify({"intent": conv["intent"], "say": conv["say"],
                        "repeat": conv["repeat"], "question": question})

    # 2) Vraie réponse : les agents la jugent
    resultat = itw.answer(texte)
    v = resultat["verdict"]
    crit, etoiles = calculer(resultat["observer"], resultat["expert"]["score"], resultat["hr"]["score"])
    etat["lignes"].append({"q": question, "contenu": crit["contenu"], "structure": crit["structure"],
                           "global": round(v["final"] / 5 * 100), "reaction": v["reaction"]})
    glob = round(sum(l["global"] for l in etat["lignes"]) / len(etat["lignes"]))
    suivante = question_suivante(itw)

    exemple_ok = categorie in CATEGORIES_EXEMPLE
    indices = "Expert : %s RH : %s" % (resultat["expert"]["thinks"], resultat["hr"]["thinks"])
    react = reagir(claire, texte, question, v["reaction"], indices,
                   demander_exemple=exemple_ok, debutant=etat["debutant"]) if claire else None
    if claire and suivante:
        claire.note("assistant", suivante.content)         # Thomas se souvient de la nouvelle question

    return jsonify({
        "reaction": v["reaction"], "next_action": v["next_action"], "final": v["final"],
        "disagreement": v["disagreement"], "expert": resultat["expert"], "hr": resultat["hr"],
        "nickname": resultat["observer"].get("nickname"), "highlighted": resultat["observer"].get("highlighted"),
        "remark": remark(resultat["observer"], lang), "react": react,
        "criteres": crit, "star": etoiles, "bilan": {"global": glob, "lignes": etat["lignes"]},
        "next_question": question_vers_dict(suivante),
    })


@app.route("/log")
def log():
    itw = etat["interview"]
    return jsonify({"log": [str(m) for m in itw.orch.log] if itw else []})


if __name__ == "__main__":
    app.run(port=5000, debug=False)