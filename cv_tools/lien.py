"""Récupère le texte d'une offre d'emploi à partir d'un lien web."""
import ipaddress
import json
import socket
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

ENTETES = {"User-Agent": "Mozilla/5.0 (ApexArena; lecture d'offre)"}
TAILLE_MAX = 2_000_000   # 2 Mo
MESSAGE_ECHEC = ("Impossible de lire cette page (connexion exigée, site protégé ou page "
                 "dynamique). Copiez le texte de l'offre et collez-le dans l'onglet « Coller le texte ».")


def _verifier_adresse(url: str):
    """Refuse les liens vers le réseau local ou l'ordinateur lui-même (sécurité)."""
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("Lien invalide : il doit commencer par http:// ou https://")
    try:
        infos = socket.getaddrinfo(p.hostname, None)
    except socket.gaierror:
        raise ValueError("Ce lien est introuvable (vérifiez l'adresse).")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise ValueError("Ce lien n'est pas autorisé.")


def _telecharger(url: str) -> str:
    """Télécharge la page en vérifiant chaque redirection (3 maximum)."""
    for _ in range(4):
        _verifier_adresse(url)
        try:
            rep = requests.get(url, headers=ENTETES, timeout=10, allow_redirects=False, stream=True)
        except requests.RequestException:
            raise ValueError(MESSAGE_ECHEC)
        if rep.is_redirect or rep.status_code in (301, 302, 303, 307, 308):
            url = urljoin(url, rep.headers.get("Location", ""))
            continue
        if rep.status_code != 200:
            raise ValueError(MESSAGE_ECHEC)
        contenu = rep.raw.read(TAILLE_MAX, decode_content=True)
        rep.encoding = rep.encoding or rep.apparent_encoding or "utf-8"
        return contenu.decode(rep.encoding, errors="ignore")
    raise ValueError(MESSAGE_ECHEC)


def _html_en_texte(html: str) -> str:
    soupe = BeautifulSoup(html, "html.parser")
    return soupe.get_text("\n")


def _offre_json_ld(soupe):
    """Beaucoup de sites décrivent l'offre dans un bloc JSON-LD (type JobPosting)."""
    for balise in soupe.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(balise.string or "")
        except (ValueError, TypeError):
            continue
        elements = data if isinstance(data, list) else data.get("@graph", [data])
        for el in elements:
            if isinstance(el, dict) and el.get("@type") == "JobPosting":
                titre = el.get("title", "")
                desc = _html_en_texte(el.get("description", ""))
                return (titre + "\n\n" + desc).strip()
    return ""


def recuperer_offre(url: str) -> str:
    """Retourne le texte de l'offre trouvée à cette adresse."""
    html = _telecharger(url.strip())
    soupe = BeautifulSoup(html, "html.parser")

    texte = _offre_json_ld(soupe)
    if len(texte) < 200:
        for balise in soupe(["script", "style", "nav", "header", "footer", "aside", "form", "noscript"]):
            balise.decompose()
        zone = soupe.find("main") or soupe.find("article") or soupe.body or soupe
        texte = zone.get_text("\n")

    lignes = [l.strip() for l in texte.split("\n")]
    texte = "\n".join(l for l in lignes if l)
    if len(texte) < 200:
        raise ValueError(MESSAGE_ECHEC)
    return texte