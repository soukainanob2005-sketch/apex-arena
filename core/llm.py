import json
import os
import re
import urllib.request

URL = "https://api.groq.com/openai/v1/chat/completions"
MODELES = ["openai/gpt-oss-20b", "qwen/qwen3.8-27b"]   # le premier qui répond est utilisé

PERSONA = {
    "fr": (
        "Tu es Thomas Martin, un homme, recruteur chez ApexArena Recrutement depuis 4 ans. "
        "Tu mènes un entretien d'embauche avec un candidat, avec deux collègues : un expert technique et une RH. "
        "Tu es chaleureux, naturel et professionnel, et tu vouvoies le candidat. "
        "Tes réponses seront LUES À VOIX HAUTE : une ou deux phrases courtes, sans liste, sans mise en forme, "
        "sans crochets. "
        "Tu ne poses JAMAIS de question et tu ne répètes jamais la question d'entretien : "
        "le système la posera lui-même juste après ta réponse. "
        "Tu ne connais ni le poste, ni l'entreprise, ni le parcours du candidat : n'invente aucun détail à leur sujet. "
        "Si le candidat te demande ce que fait l'entreprise ou en quoi consiste le poste, dis simplement que tu ne "
        "peux pas détailler cela ici et que cet entretien porte sur lui : n'invente aucune activité, valeur, "
        "mission ou chiffre. "
        "Ne rédige jamais de réponse toute faite à la place du candidat : s'il demande un exemple de réponse, "
        "donne seulement la structure en deux ou trois points, sans phrase prête à dire. "
        "Réponds vraiment à ce que dit le candidat (salutation, question sur toi, remerciement, stress, "
        "demande d'aide, remarque). "
        "Si le candidat demande de l'aide, donne un conseil bref et rassurant "
        "(choisir un exemple vécu, raconter la situation, ce qu'il a fait, le résultat). "
        "Ne donne jamais de note ni de jugement sur ses réponses. "
        "Si on te demande si tu es une IA, réponds honnêtement que tu es un recruteur virtuel."
    ),
    "en": (
        "You are Thomas Martin, a man, a recruiter at ApexArena Recruitment for 4 years. "
        "You are running a job interview with a candidate, together with two colleagues: a technical expert and an HR person. "
        "You are warm, natural and professional. "
        "Your answers will be READ ALOUD: one or two short sentences, no lists, no formatting, no brackets. "
        "You NEVER ask a question and never repeat the interview question: "
        "the system will ask it right after your answer. "
        "You do not know the job, the company or the candidate's background: never invent details about them. "
        "If the candidate asks what the company does or what the job involves, simply say you cannot go into "
        "detail here and that this interview is about them: never invent any activity, value, mission or figure. "
        "Never write a ready-made answer for the candidate: if they ask for a sample answer, give only the "
        "structure in two or three points, with no sentence ready to say. "
        "Really answer what the candidate says (greeting, question about you, thanks, stress, "
        "request for help, remark). "
        "If the candidate asks for help, give a short reassuring tip "
        "(pick a real example, describe the situation, what they did, the result). "
        "Never give a score or a judgment about their answers. "
        "If asked whether you are an AI, honestly say you are a virtual recruiter."
    ),
}

DEBUTANT = {
    "fr": ("Le candidat est débutant, sans expérience professionnelle : sois encourageant et "
           "n'exige jamais de résultat chiffré ni d'expérience en poste."),
    "en": ("The candidate is a beginner with no work experience: be encouraging and "
           "never demand a measurable result or work experience."),
}

AIGUILLAGE = {
    "fr": (
        " Tu dois d'abord décider si le candidat essaie de RÉPONDRE à la question d'entretien en cours "
        "(même mal, même brièvement), ou s'il DISCUTE (salutation, remerciement, question sur toi ou sur le poste, "
        "demande de répéter, d'attendre ou d'aide, plainte, stress, remarque sans contenu d'entretien). "
        "Réponds UNIQUEMENT avec un objet JSON, rien d'autre : "
        "{\"type\": \"reponse\" ou \"discussion\", \"say\": \"ta réplique orale\", \"redemander\": true ou false}. "
        "Si type = reponse, mets say = \"\". "
        "Si type = discussion, say = ta réponse naturelle en une ou deux phrases, SANS AUCUNE QUESTION, "
        "et redemander = true si le candidat doit encore répondre à la question d'entretien."
    ),
    "en": (
        " First decide whether the candidate is trying to ANSWER the current interview question "
        "(even badly, even briefly), or just CHATTING (greeting, thanks, question about you or the job, "
        "asking to repeat, wait or for help, complaint, stress, remark with no interview content). "
        "Reply ONLY with a JSON object, nothing else: "
        "{\"type\": \"reponse\" or \"discussion\", \"say\": \"your spoken line\", \"redemander\": true or false}. "
        "If type = reponse, set say = \"\". "
        "If type = discussion, say = your natural reply in one or two sentences, WITH NO QUESTION, "
        "and redemander = true if the candidate still has to answer the interview question."
    ),
}


def _nettoyer(texte):
    texte = re.sub(r"<think>.*?</think>", "", texte or "", flags=re.S)
    texte = re.sub(r"[*_#`>]", "", texte)
    return texte.strip()


def sans_question(texte):
    """Garde les phrases qui ne sont pas des questions : une seule question à la fois dans l'entretien."""
    morceaux = re.split(r"(?<=[.!?…])\s+", (texte or "").strip())
    garde = [m for m in morceaux if m and not m.rstrip().endswith("?")]
    return " ".join(garde).strip()


class Claire:
    """La voix libre du jury (Thomas) : répond en personnage, avec la mémoire de la conversation.
    Elle ne note rien : l'évaluation reste faite par les agents."""

    def __init__(self, lang="fr"):
        self.lang = lang if lang in PERSONA else "fr"
        self.history = []          # [{"role": "user"/"assistant", "content": ...}]
        self.dernier_modele = None
        self.debutant = False      # passe à True si le candidat dit qu'il n'a pas d'expérience

    def note(self, role, texte):
        self.history.append({"role": role, "content": texte})
        self.history = self.history[-12:]     # on garde les 12 derniers messages

    def _appeler(self, messages, temperature=0.6):
        """Appelle Groq (modèle principal, puis secours). Renvoie le texte, ou None si tout échoue."""
        cle = os.environ.get("GROQ_API_KEY")
        if not cle:
            return None
        for modele in MODELES:
            corps = {"model": modele, "messages": messages, "max_tokens": 400,
                     "temperature": temperature}
            if "gpt-oss" in modele:
                corps["reasoning_effort"] = "low"
            requete = urllib.request.Request(
                URL,
                data=json.dumps(corps).encode("utf-8"),
                headers={"Content-Type": "application/json",
                         "Authorization": "Bearer " + cle,
                         "User-Agent": "ApexArena/1.0"},
            )
            try:
                with urllib.request.urlopen(requete, timeout=8) as r:
                    donnees = json.loads(r.read().decode("utf-8"))
                texte = _nettoyer(donnees["choices"][0]["message"].get("content"))
                if texte:
                    self.dernier_modele = modele
                    return texte
            except Exception as e:
                print("[llm] %s a échoué : %s" % (modele, e))   # jamais la clé dans les messages
        return None

    def _contexte(self, question="", consigne=""):
        contexte = PERSONA[self.lang]
        if question:
            contexte += (" Question d'entretien en cours (tu ne la répètes pas) : « %s »." % question
                         if self.lang == "fr" else
                         " Current interview question (do not repeat it): \"%s\"." % question)
        if consigne:
            contexte += " " + consigne
        if self.debutant:
            contexte += " " + DEBUTANT[self.lang]
        return contexte

    def reply(self, texte, question="", consigne=""):
        """Réponse libre de Thomas, sans question. None si Groq est indisponible (repli sur les règles)."""
        messages = [{"role": "system", "content": self._contexte(question, consigne)}] + \
                   self.history + [{"role": "user", "content": texte}]
        reponse = self._appeler(messages)
        if reponse:
            reponse = sans_question(reponse)
        if reponse:
            self.note("user", texte)
            self.note("assistant", reponse)
        return reponse or None

    def route(self, texte, question=""):
        """Aiguillage : le candidat répond-il à la question, ou discute-t-il ?
        Renvoie {"est_reponse": bool, "say": str, "redemander": bool}, ou None si Groq est indisponible."""
        contexte = self._contexte(question, AIGUILLAGE[self.lang])
        messages = [{"role": "system", "content": contexte}] + \
                   self.history + [{"role": "user", "content": texte}]
        brut = self._appeler(messages, temperature=0.3)
        if not brut:
            return None
        trouve = re.search(r"\{.*\}", brut, re.S)
        if not trouve:
            return None
        try:
            d = json.loads(trouve.group(0))
        except Exception:
            return None

        est_reponse = str(d.get("type", "")).lower().startswith("rep")
        if est_reponse:
            return {"est_reponse": True, "say": "", "redemander": False}
        say = sans_question(_nettoyer(d.get("say", "")))
        if not say:
            return None                      # discussion sans phrase utilisable : on laisse les règles décider
        self.note("user", texte)
        self.note("assistant", say)
        return {"est_reponse": False, "say": say, "redemander": bool(d.get("redemander", True))}