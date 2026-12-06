def classify_answer(question: str, answer: str) -> dict:
    """Version provisoire : sera remplacée par le vrai modèle ML de B."""
    words = len(answer.split())
    if words < 20:
        return {"label": "faible", "confidence": 0.6}
    if words < 40:
        return {"label": "moyen", "confidence": 0.6}
    return {"label": "bon", "confidence": 0.6}