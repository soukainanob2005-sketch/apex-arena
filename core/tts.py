import asyncio
import base64

import edge_tts
from flask import Blueprint, jsonify, request

tts_bp = Blueprint("tts", __name__)

VOIX = {"fr": "fr-FR-HenriNeural", "en": "en-US-GuyNeural"}


async def _synth(texte, voix):
    """Génère l'audio mp3 et le temps de chaque mot (en millisecondes)."""
    try:
        com = edge_tts.Communicate(texte, voix, boundary="WordBoundary")
    except TypeError:                       # ancienne version d'edge-tts
        com = edge_tts.Communicate(texte, voix)
    audio = bytearray()
    mots = []
    async for morceau in com.stream():
        if morceau["type"] == "audio":
            audio.extend(morceau["data"])
        elif morceau["type"] == "WordBoundary":
            mots.append({
                "text": morceau["text"],
                "offset": morceau["offset"] / 10000,      # unités de 100 ns -> ms
                "duration": morceau["duration"] / 10000,
            })
    return bytes(audio), mots


@tts_bp.route("/tts", methods=["POST"])
def tts():
    donnees = request.get_json(force=True)
    texte = (donnees.get("text") or "").strip()
    lang = donnees.get("lang", "fr")
    if not texte:
        return jsonify({"error": "texte vide"}), 400
    try:
        audio, mots = asyncio.run(_synth(texte, VOIX.get(lang, VOIX["fr"])))
    except Exception as e:
        print("[tts] erreur :", e)
        return jsonify({"error": str(e)}), 500
    return jsonify({"audio": base64.b64encode(audio).decode("ascii"), "words": mots})