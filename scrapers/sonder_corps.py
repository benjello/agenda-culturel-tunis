"""Affiche le texte d'une page HTML avec ses liens et balises de structure (aide à écrire un lecteur).

  python3 -m scrapers.sonder_corps fichier.html [nb_caractères]
"""
import re
import sys

BALISES = r"(a|button|h\d|time|p|li|span|img|div)"


def corps(html: str) -> str:
    html = html[html.find("<body"):]
    html = re.sub(r"<script.*?</script>|<style.*?</style>|<svg.*?</svg>", "", html, flags=re.S)
    html = re.sub(r"\sclass=\"[^\"]*\"|\sstyle=\"[^\"]*\"", "", html)
    html = re.sub(rf"<(?!/?{BALISES}\b)[^>]+>", "", html)
    return re.sub(r"\n\s*\n+", "\n", re.sub(r">\s*<", ">\n<", html))


if __name__ == "__main__":
    texte = corps(open(sys.argv[1], encoding="utf-8", errors="replace").read())
    print(texte[:int(sys.argv[2]) if len(sys.argv) > 2 else 7000])
