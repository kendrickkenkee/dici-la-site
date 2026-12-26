#!/usr/bin/env python3
"""Fabrique la rubrique « Articles » de dici-la.fr à partir des fichiers Markdown de articles/sources/.

Usage, depuis la racine du dépôt :  python3 outils/articles.py

Chaque source commence par un en-tête entre deux lignes « --- » :
    titre: le titre (70 caractères au plus)
    description: la phrase affichée sous le lien dans Google (110 à 160 caractères)
    date: 2026-12-20
    slug: nom-de-la-page (minuscules, chiffres, tirets)
    rubrique: Appels | Jeux et idées | Petits | Ados | Retrouvailles | Fêtes | Organisation
    lien_appli: une phrase sur ce que fait D'ici là pour ce sujet

Texte : « ## » partie, « ### » sous-partie, « - » liste, « 1. » liste numérotée,
« > » encadré, **gras**, *italique*, [lien](adresse). Une ligne vide sépare les paragraphes.

Le pied de page est repris de index.html (une seule source pour le contact et les liens).
Le script écrit articles/<slug>.html, articles/index.html, sitemap.xml et robots.txt.
"""
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SOURCES = RACINE / "articles" / "sources"
SORTIE = RACINE / "articles"
SITE = "https://dici-la.fr"
PLAY = "https://play.google.com/store/apps/details?id=com.dicila.app"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]
CHAMPS = ["titre", "description", "date", "slug", "rubrique", "lien_appli"]


def date_fr(d):
    a, m, j = (int(x) for x in d.split("-"))
    return f"{j}{'er' if j == 1 else ''} {MOIS[m - 1]} {a}"


def ancre(titre):
    t = titre.lower()
    for a, b in (("àâä", "a"), ("éèêë", "e"), ("îï", "i"), ("ôö", "o"), ("ùûü", "u"), ("ç", "c"), ("œ", "oe")):
        for c in a:
            t = t.replace(c, b)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:60]


def typo(s):
    """Apostrophes courbes et espaces insécables fines avant ? ! : ; » et après «."""
    s = s.replace("'", "’")
    s = re.sub(r" ([?!:;»])", "\u202f\\1", s)
    s = s.replace("« ", "«\u202f")
    return s


def en_ligne(t):
    """Gras, italique et liens, sur une ligne déjà échappée."""
    def lien(m):
        cible = m.group(2)
        ext = ' rel="noopener"' if cible.startswith("http") else ""
        return f'<a href="{cible}"{ext}>{m.group(1)}</a>'
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lien, t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    return t


def vers_html(md):
    """Petit convertisseur Markdown. Renvoie (html, sommaire)."""
    out, sommaire = [], []
    para, liste, typ, encadre = [], [], None, []
    debut = [1]

    def ech(s):
        return en_ligne(html.escape(typo(s), quote=False))

    def fin_para():
        nonlocal para
        if para:
            out.append(f"<p>{ech(' '.join(para))}</p>")
            para = []

    def fin_liste():
        nonlocal liste, typ
        if liste:
            attr = f' start="{debut[0]}"' if typ == "ol" and debut[0] != 1 else ""
            out.append(f"<{typ}{attr}>" + "".join(f"<li>{ech(x)}</li>" for x in liste) + f"</{typ}>")
            liste, typ = [], None

    def fin_encadre():
        nonlocal encadre
        if encadre:
            blocs = [" ".join(b.split()) for b in "\n".join(encadre).split("\n\n") if b.strip()]
            out.append('<aside class="encadre-article">' + "".join(f"<p>{ech(b)}</p>" for b in blocs) + "</aside>")
            encadre = []

    def tout():
        fin_para(); fin_liste(); fin_encadre()

    for brute in md.strip("\n").split("\n"):
        s = brute.rstrip()
        if not s.strip():
            if encadre:
                encadre.append("")
            else:
                fin_para(); fin_liste()
            continue
        if s.startswith(">"):
            fin_para(); fin_liste()
            encadre.append(s[1:].strip())
            continue
        fin_encadre()
        if s.startswith("### "):
            tout(); out.append(f"<h3>{ech(s[4:].strip())}</h3>")
        elif s.startswith("## "):
            tout()
            titre = s[3:].strip()
            ident = ancre(titre)
            sommaire.append((ident, titre))
            out.append(f'<h2 id="{ident}">{ech(titre)}</h2>')
        elif s.startswith("- "):
            fin_para()
            if typ == "ol":
                fin_liste()
            typ = "ul"; liste.append(s[2:].strip())
        elif re.match(r"^\d+\. ", s):
            fin_para()
            if typ == "ul":
                fin_liste()
            if not liste:
                debut[0] = int(s.split(".", 1)[0])
            typ = "ol"; liste.append(re.sub(r"^\d+\. ", "", s).strip())
        else:
            fin_liste()
            para.append(s.strip())
    tout()
    return "\n".join(out), sommaire


def lire(f):
    t = f.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", t, re.S)
    if not m:
        sys.exit(f"{f.name} : en-tête « --- » manquant")
    meta = {}
    for l in m.group(1).split("\n"):
        if ":" in l:
            k, v = l.split(":", 1)
            meta[k.strip()] = v.strip()
    manque = [c for c in CHAMPS if not meta.get(c)]
    if manque:
        sys.exit(f"{f.name} : champs manquants {manque}")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", meta["slug"]):
        sys.exit(f"{f.name} : slug invalide")
    date.fromisoformat(meta["date"])
    for c in ("titre", "description", "lien_appli", "rubrique"):
        meta[c] = typo(meta[c])
    meta["corps"] = m.group(2)
    meta["fichier"] = f.name
    return meta


def pied_depuis_accueil():
    """Reprend le pied de page de index.html et corrige les liens pour le dossier articles/."""
    t = (RACINE / "index.html").read_text(encoding="utf-8")
    m = re.search(r'  <footer class="bas">.*?</footer>', t, re.S)
    if not m:
        sys.exit("Pied de page introuvable dans index.html")
    pied = m.group(0)
    pied = re.sub(r'(href|src)="(?!https?:|mailto:|#|/)([^"]+)"', r'\1="../\2"', pied)
    return pied.replace('href="../articles/"', 'href="./"')


def entete(titre, description, canon, type_og):
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(titre)}</title>
  <meta name="description" content="{html.escape(description)}">
  <meta name="theme-color" content="#C8372D">
  <meta property="og:type" content="{type_og}">
  <meta property="og:title" content="{html.escape(titre)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:image" content="{SITE}/icone.png">
  <meta property="og:url" content="{canon}">
  <meta property="og:locale" content="fr_FR">
  <link rel="canonical" href="{canon}">
  <link rel="icon" type="image/png" href="../favicon.png">
  <link rel="stylesheet" href="../style.css">
</head>
<body>
  <header class="haut" id="haut">
    <div class="conteneur">
      <a class="marque" href="../index.html" aria-label="D’ici là, accueil"><img src="../icone.png" alt="" width="38" height="38">D’ici là</a>
      <button class="burger" type="button" aria-expanded="false" aria-controls="menu" aria-label="Ouvrir le menu"><span></span></button>
      <nav class="menu" id="menu" aria-label="Menu principal">
        <a href="https://play.google.com/store/apps/details?id=com.dicila.app" rel="noopener">L’appli</a>
        <a href="../index.html#essayer">Essayer</a>
        <a href="./" aria-current="page">Articles</a>
        <a href="../index.html#offre">Prix</a>
        <a class="bouton petit" href="{PLAY}" rel="noopener">Télécharger</a>
      </nav>
    </div>
  </header>
"""


def fin(pied):
    return f"""
{pied}

  <script src="../site.js" defer></script>
</body>
</html>
"""


BOUTON_PLAY = f"""<a class="play" href="{PLAY}" rel="noopener">
        <svg viewBox="0 0 28 28" aria-hidden="true"><path d="M7 4.5v19a1 1 0 0 0 1.5.9l16-9.5a1 1 0 0 0 0-1.8l-16-9.5A1 1 0 0 0 7 4.5z" fill="currentColor"/></svg>
        <span><small>Disponible sur</small><strong>Google Play</strong></span>
      </a>"""


def page_article(a, tous, pied):
    corps, sommaire = vers_html(a["corps"])
    canon = f"{SITE}/articles/{a['slug']}.html"
    mots = len(re.findall(r"\w+", a["corps"]))
    minutes = max(2, round(mots / 220))
    autres = [x for x in tous if x["slug"] != a["slug"]]
    proches = [x for x in autres if x["rubrique"] == a["rubrique"]][:3]
    proches += [x for x in autres if x not in proches][: 3 - len(proches)]
    donnees = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Article", "headline": a["titre"], "description": a["description"],
             "datePublished": a["date"], "dateModified": a.get("maj", a["date"]),
             "inLanguage": "fr-FR", "mainEntityOfPage": canon, "image": f"{SITE}/icone.png",
             "author": {"@type": "Organization", "name": "L’équipe D’ici là", "url": f"{SITE}/"},
             "publisher": {"@type": "Organization", "name": "D’ici là",
                           "logo": {"@type": "ImageObject", "url": f"{SITE}/icone.png"}}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Accueil", "item": f"{SITE}/"},
                {"@type": "ListItem", "position": 2, "name": "Articles", "item": f"{SITE}/articles/"},
                {"@type": "ListItem", "position": 3, "name": a["titre"], "item": canon}]},
        ],
    }
    som = ""
    if len(sommaire) >= 3:
        som = ('<nav class="sommaire" aria-label="Dans cet article"><p>Dans cet article</p><ol>'
               + "".join(f'<li><a href="#{i}">{html.escape(typo(t))}</a></li>' for i, t in sommaire) + "</ol></nav>")
    lire_aussi = "".join(f'<li><a href="{x["slug"]}.html">{html.escape(x["titre"])}</a></li>' for x in proches)
    return entete(f"{a['titre']} · D’ici là", a["description"], canon, "article") + f"""
  <main class="conteneur page article">
    <p class="fil"><a href="../index.html">Accueil</a> › <a href="./">Articles</a> › {html.escape(a['rubrique'])}</p>
    <h1>{html.escape(a['titre'])}</h1>
    <p class="mise-a-jour">Par l’équipe D’ici là · {date_fr(a['date'])} · {minutes} min de lecture</p>
    {som}
    <div class="texte-article">
{corps}
    </div>
    <aside class="appel-appli">
      <p class="surtitre">Avec D’ici là</p>
      <p>{html.escape(a['lien_appli'])}</p>
      <p class="petit-texte">Gratuit pour commencer, sans compte et sans publicité. 14 jours de Plus offerts à l’installation, sans carte bancaire.</p>
      {BOUTON_PLAY}
    </aside>
    <section class="lire-aussi" aria-labelledby="lire-aussi">
      <h2 id="lire-aussi">À lire aussi</h2>
      <ul>{lire_aussi}</ul>
      <p><a href="./">Tous les articles</a></p>
    </section>
  </main>
  <script type="application/ld+json">{json.dumps(donnees, ensure_ascii=False)}</script>
""" + fin(pied)


def page_liste(tous, pied):
    cartes = "".join(f"""
      <li class="carte-article">
        <p class="rubrique">{html.escape(a['rubrique'])}</p>
        <h2><a href="{a['slug']}.html">{html.escape(a['titre'])}</a></h2>
        <p>{html.escape(a['description'])}</p>
        <p class="date">{date_fr(a['date'])}</p>
      </li>""" for a in tous)
    desc = ("Idées concrètes pour le parent qui vit loin de son enfant : quoi lui dire au téléphone, "
            "jeux en appel vidéo, histoires, rituels, retrouvailles.")
    return entete("Articles : garder le lien avec son enfant à distance · D’ici là", desc,
                  f"{SITE}/articles/", "website") + f"""
  <main class="conteneur page articles-liste">
    <h1>Garder le lien, même de loin</h1>
    <p class="chapeau">Des idées concrètes pour le parent qui vit loin de son enfant : quoi lui dire au téléphone, à quoi jouer en appel vidéo, comment préparer les retrouvailles. Écrites par l’équipe de D’ici là, de parent à parent.</p>
    <ul class="grille-articles">{cartes}
    </ul>
  </main>
""" + fin(pied)


def plan(tous):
    pages = [("", None), ("articles/", tous[0]["date"] if tous else None),
             ("confidentialite.html", None), ("mentions-legales.html", None)]
    pages += [(f"articles/{a['slug']}.html", a.get("maj", a["date"])) for a in tous]
    lignes = "".join(f"  <url><loc>{SITE}/{p}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>\n"
                     for p, d in pages)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{lignes}</urlset>\n')


def main():
    # Le plus récent d'abord ; le même jour, ordre des noms de fichiers (01-…, 02-…).
    tous = sorted((lire(f) for f in SOURCES.glob("*.md")), key=lambda a: a["fichier"])
    tous.sort(key=lambda a: a["date"], reverse=True)
    slugs = [a["slug"] for a in tous]
    if len(slugs) != len(set(slugs)):
        sys.exit("Deux articles ont le même slug")
    pied = pied_depuis_accueil()
    for a in tous:
        (SORTIE / f"{a['slug']}.html").write_text(page_article(a, tous, pied), encoding="utf-8")
    (SORTIE / "index.html").write_text(page_liste(tous, pied), encoding="utf-8")
    (RACINE / "sitemap.xml").write_text(plan(tous), encoding="utf-8")
    (RACINE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /articles/sources/\nDisallow: /outils/\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    print(f"{len(tous)} articles écrits, plus la liste, sitemap.xml et robots.txt.")


if __name__ == "__main__":
    main()
