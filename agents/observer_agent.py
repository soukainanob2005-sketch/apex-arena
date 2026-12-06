import html
import re
from collections import Counter

from core.agent import Agent
from core.message import Message

# Dictionnaires par langue
LEXICONS = {
    "fr": {
        "fillers": ["euh", "heu", "bah", "ben", "genre", "du coup", "en fait",
                    "voilà", "enfin", "quoi", "tu vois", "vous voyez",
                    "disons", "comment dire"],
        "hedges": ["peut-être", "je pense que", "je crois", "un peu", "plutôt",
                   "à peu près", "je suppose", "il me semble", "normalement",
                   "j'essaie de"],
        "power": ["j'ai conçu", "j'ai dirigé", "j'ai développé", "j'ai résolu",
                  "j'ai livré", "j'ai automatisé", "j'ai amélioré", "j'ai réduit",
                  "j'ai augmenté", "j'ai créé", "j'ai mis en place", "j'ai piloté",
                  "j'ai optimisé"],
        "star": {
            "situation": r"\b(quand|lorsque|dans le cadre|à l'époque|pendant|lors de)\b",
            "task": r"\b(mon rôle|ma mission|j'étais chargé|objectif|je devais|il fallait)\b",
            "action": r"\b(j'ai|nous avons|j'ai décidé|j'ai mis)\b",
            "result": r"\b(résultat|grâce à|au final|ce qui a permis|réduit|augmenté)\b|\d+\s?%",
        },
        "nicknames": {
            "filler": "Le Roi du « {} »",
            "hedge": "Le Prudent",
            "power": "Le Bâtisseur",
            "clean": "Le Métronome",
            "short": "Le Minimaliste",
        },
    },
    "en": {
        "fillers": ["um", "uh", "like", "you know", "basically", "actually",
                    "i mean", "kind of", "sort of", "well", "so yeah", "right"],
        "hedges": ["maybe", "i think", "i guess", "i suppose", "probably",
                   "a bit", "somewhat", "i believe", "hopefully", "i try to"],
        "power": ["i led", "i built", "i designed", "i developed", "i solved",
                  "i delivered", "i automated", "i improved", "i reduced",
                  "i increased", "i created", "i launched", "i optimized"],
        "star": {
            "situation": r"\b(when|while|during|at the time|in the context of)\b",
            "task": r"\b(my role|my task|i was responsible|goal|i had to|we needed)\b",
            "action": r"\b(i did|i decided|we did|i implemented|i set up|i)\b",
            "result": r"\b(result|thanks to|in the end|which allowed|reduced|increased)\b|\d+\s?%",
        },
        "nicknames": {
            "filler": "The \"{}\" Machine",
            "hedge": "The Cautious One",
            "power": "The Builder",
            "clean": "The Metronome",
            "short": "The Minimalist",
        },
    },
}

NUMBER_PATTERN = r"\d+(?:[.,]\d+)?\s?%?"


def normalize(text: str) -> str:
    """Remplace l'apostrophe courbe (même longueur : les positions restent justes)."""
    return text.replace("’", "'")


def find_phrases(text: str, phrases: list) -> list:
    """Retourne (début, fin, expression) pour chaque expression trouvée."""
    found = []
    low = text.lower()
    for p in phrases:
        for m in re.finditer(rf"(?<!\w){re.escape(p)}(?!\w)", low):
            found.append((m.start(), m.end(), p))
    return found


def highlight(text: str, lang: str) -> str:
    """Retourne le texte en HTML avec les mots colorés."""
    text = normalize(text)
    lex = LEXICONS[lang]
    spans = []
    for kind, color in (("fillers", "#f59e0b"), ("hedges", "#3b82f6"), ("power", "#16a34a")):
        for start, end, _ in find_phrases(text, lex[kind]):
            spans.append((start, end, color))
    for m in re.finditer(NUMBER_PATTERN, text):
        spans.append((m.start(), m.end(), "#8b5cf6"))

    spans.sort()
    result, pos = [], 0
    for start, end, color in spans:
        if start < pos:              # on ignore les chevauchements
            continue
        result.append(html.escape(text[pos:start]))
        result.append(f'<mark style="background:{color}33;color:{color};'
                      f'border-radius:4px;padding:0 3px">{html.escape(text[start:end])}</mark>')
        pos = end
    result.append(html.escape(text[pos:]))
    return "".join(result)


def analyze(text: str, lang: str = "fr") -> dict:
    text = normalize(text)
    lex = LEXICONS[lang]
    words = len(text.split())

    fillers = find_phrases(text, lex["fillers"])
    hedges = find_phrases(text, lex["hedges"])
    power = find_phrases(text, lex["power"])
    numbers = re.findall(NUMBER_PATTERN, text)
    star = {k: bool(re.search(p, text, re.IGNORECASE)) for k, p in lex["star"].items()}

    filler_rate = round(len(fillers) / max(words, 1) * 100, 1)   # pour 100 mots

    # Score de confiance (0 à 100)
    score = 50
    score += 10 * len(power) + 8 * len(numbers) + 5 * sum(star.values())
    score -= 3 * filler_rate + 5 * len(hedges)
    if words < 15:
        score -= 20
    score = max(0, min(100, round(score)))

    # Surnom
    n = lex["nicknames"]
    if words < 15:
        nickname = n["short"]
    elif fillers and filler_rate >= 3:
        top = Counter(p for _, _, p in fillers).most_common(1)[0][0]
        nickname = n["filler"].format(top)
    elif len(hedges) >= 3:
        nickname = n["hedge"]
    elif len(power) >= 2:
        nickname = n["power"]
    else:
        nickname = n["clean"]

    return {
        "words": words,
        "fillers": [p for _, _, p in fillers],
        "filler_rate": filler_rate,
        "hedges": [p for _, _, p in hedges],
        "power_words": [p for _, _, p in power],
        "numbers": [x.strip() for x in numbers],
        "star": star,
        "confidence": score,
        "nickname": nickname,
        "highlighted": highlight(text, lang),
    }


class ObserverAgent(Agent):
    def __init__(self, name: str, role: str, lang: str = "fr"):
        super().__init__(name, role)
        self.lang = lang

    def handle(self, message: Message) -> Message:
        result = analyze(message.content, self.lang)
        summary = (f"Confiance {result['confidence']}/100, "
                   f"{len(result['fillers'])} tic(s), surnom : {result['nickname']}")
        return Message(self.name, message.sender, summary, result)