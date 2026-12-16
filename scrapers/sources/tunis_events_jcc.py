"""Séances des Journées Cinématographiques de Carthage (JCC) lues sur tunis.events.

La page https://tunis.events/en/jcc-2026/programme reprend la grille officielle jour par jour
(heure, film, salle, ville, prix) : tous les jours sont dans la page, sans JavaScript.
Résultat : un événement par film et par salle (catégorie cinéma, festival « jcc »), avec toutes ses
séances (jour et heure), comme les films à l'affiche des cinémas.

Options :
  annee   année des séances si la page ne la donne pas (défaut : année en cours)
  festival  identifiant du festival dans _data/festivals.yml (défaut : jcc)
"""
from __future__ import annotations

import datetime as dt
import re
from urllib.parse import urljoin

from ..commun import Evenement, film, page, propre, slug

MOIS = {m: i for i, ms in enumerate([
    ("january", "janvier"), ("february", "fevrier", "février"), ("march", "mars"), ("april", "avril"),
    ("may", "mai"), ("june", "juin"), ("july", "juillet"), ("august", "aout", "août"),
    ("september", "septembre"), ("october", "octobre"), ("november", "novembre"),
    ("december", "decembre", "décembre")], 1) for m in ms}
_JOUR = re.compile(r"\b(\d{1,2})\s+([A-Za-zéûè]+)", re.I)
_HEURE = re.compile(r"(\d{1,2}):(\d{2})")


def _jour(texte: str, annee: int) -> dt.date | None:
    for m in _JOUR.finditer(texte):
        mois = MOIS.get(m.group(2).lower())
        if mois:
            try:
                return dt.date(annee, mois, int(m.group(1)))
            except ValueError:
                return None
    return None


def recuperer(source: dict) -> list[Evenement]:
    opts = source.get("options") or {}
    soup = page(source["url"])
    texte = soup.get_text(" ")
    m = re.search(r"\b(20\d\d)\b", texte)
    annee = int(opts.get("annee") or (m.group(1) if m else dt.date.today().year))
    films: dict[tuple, dict] = {}
    for titre_jour in soup.find_all(["h2", "h3"]):
        jour = _jour(propre(titre_jour.get_text(" ")), annee)
        liste = titre_jour.find_next("ul") if jour else None
        if not liste:
            continue
        for li in liste.find_all("li", recursive=False):
            h = _HEURE.search(li.get_text(" "))
            lien = next((a for a in li.find_all("a", href=True) if "/events/" in a["href"]), None)
            salle = next((a for a in li.find_all("a", href=True) if "#salle" in a["href"]), None)
            if not (h and lien and salle):
                continue
            titre, lieu = propre(lien.get_text(" ")), propre(salle.get_text(" "))
            ville = propre(salle.parent.get_text(" ").replace(salle.get_text(" "), "", 1)).strip("· ").strip()
            prix = next((propre(p.get_text(" ")) for p in li.find_all(["p", "span"])
                         if re.fullmatch(r"\d+\s*(?:TND|DT)", propre(p.get_text(" ")), re.I)), "")
            img = li.find("img")
            f = films.setdefault((slug(lieu), slug(titre)), {
                "titre": titre, "lien": urljoin(source["url"], lien["href"]), "lieu": lieu, "adresse": ville,
                "prix": prix, "image": (img.get("src") or "") if img else "", "jours": set()})
            f["jours"].add(f"{jour.isoformat()} {int(h.group(1)):02d}:{h.group(2)}")
    if not films:
        raise RuntimeError("aucune séance dans la grille du programme (page modifiée ?)")
    res = []
    for f in films.values():
        e = film(f["titre"], f["lien"], f["lieu"], f["jours"], f["adresse"], prix=f["prix"], image=f["image"])
        if e:
            e.festival = opts.get("festival", "jcc")
            res.append(e)
    return res
