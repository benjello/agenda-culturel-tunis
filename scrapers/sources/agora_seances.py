"""Séances de L'Agora (La Marsa), nouveau site Next.js lagoramarsa.tn (page « Séances »).

Depuis décembre 2026, l'ancienne billetterie WooCommerce de lagora.tn n'existe plus : la page
https://www.lagoramarsa.tn/seances, rendue côté serveur, liste les séances par jour. Chaque jour
commence par un titre (« Mardi », puis le numéro et le mois dans deux <span>) suivi de liens
« /reservation/... » : heure, durée, version, titre du film, réalisateur, places restantes.

Options :
  lieu       nom du lieu
  adresse    adresse du lieu
"""
from __future__ import annotations

import datetime as dt
import re
from urllib.parse import parse_qs, unquote, urljoin, urlparse

from bs4 import BeautifulSoup

from ..commun import MOIS, film, propre, telecharger

_HEURE = re.compile(r"(\d{1,2})[:hH](\d{2})")


def _image(img, base: str) -> str:
    """L'affiche vraie derrière l'adresse « /_next/image?url=... »."""
    src = (img.get("src") or "") if img else ""
    if "/_next/image" in src:
        src = unquote((parse_qs(urlparse(src.replace("&amp;", "&")).query).get("url") or [""])[0])
    return urljoin(base, src) if src else ""


def _jour(titre_jour, aujourd_hui: dt.date) -> dt.date | None:
    """Date d'un bloc de jour : numéro et mois sont les deux <span> qui suivent le titre."""
    bloc = titre_jour.find_parent("div")
    bloc = bloc.find_parent("div") if bloc else None  # le conteneur du titre et de la date
    spans = [propre(s.get_text()) for s in bloc.find_all("span") if not s.get("dir")] if bloc else []
    for i, s in enumerate(spans[:-1]):
        if s.isdigit() and spans[i + 1].lower() in MOIS:
            mois, jour = MOIS[spans[i + 1].lower()], int(s)
            for annee in (aujourd_hui.year - 1, aujourd_hui.year, aujourd_hui.year + 1):
                try:
                    d = dt.date(annee, mois, jour)
                except ValueError:
                    continue
                if abs((d - aujourd_hui).days) < 183:
                    return d
    return None


def depuis_page(html: str, source: dict, aujourd_hui: dt.date | None = None) -> list:
    o = source.get("options") or {}
    aujourd_hui = aujourd_hui or dt.date.today()
    base = source["url"]
    soupe = BeautifulSoup(html, "html.parser")
    films: dict[str, dict] = {}
    jour = None
    for el in soupe.find_all(["h2", "a"]):
        if el.name == "h2":
            jour = _jour(el, aujourd_hui)
            continue
        if not (el.get("href") or "").startswith("/reservation/") or jour is None:
            continue
        h3 = el.find("h3")
        heure = _HEURE.search(el.get_text(" "))
        if not h3 or not heure:
            continue
        for s in h3.find_all("span"):  # titre en arabe
            s.extract()
        titre = propre(h3.get_text())
        f = films.setdefault(titre, {"jours": [], "image": ""})
        f["jours"].append(f"{jour:%Y-%m-%d} {int(heure.group(1)):02d}:{heure.group(2)}")
        f["image"] = f["image"] or _image(el.find("img"), base)
    res = []
    for titre, f in films.items():
        e = film(titre, base, o.get("lieu", source["nom"]), f["jours"], o.get("adresse", ""), image=f["image"])
        if e:
            res.append(e)
    return res


def recuperer(source: dict) -> list:
    html = telecharger(source["url"])
    if "/reservation/" not in html:
        raise RuntimeError("aucune séance sur la page (site modifié ?)")
    return depuis_page(html, source)
