# -*- coding: utf-8 -*-
"""Jeu de titres pièges pour le parseur. Lancer : python scripts/test_parse.py"""
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from update_videos import (CHAMPIONS_PATH, RANK_ORDER, build_name_index,
                           canonicalize_title, display_names, load_json,
                           parse_rank, parse_title, parse_video,
                           PATCHES_PATH, ddragon_to_patch, patch_for_date)

CASES = [
    # (titre, attendu) — attendu : None = hors gabarit (ignoré), sinon un
    # dict dont chaque clé est vérifiée (role/enemy au minimum, métadonnées
    # incluses pour attraper les régressions du découpage).
    ("Nunu Top vs Riven | Unranked to Master : Emerald 2 7lp | Patch 26.17",
     {"role": "top", "enemy": "Riven", "rank": "Emerald", "division": "2",
      "lp": 7, "patch": "26.17"}),
    ("Nunu Jungle vs Ivern EUW Master 42 LP | Patch 26.17",
     {"role": "jungle", "enemy": "Ivern", "rank": "Master", "lp": 42,
      "region": "EUW", "patch": "26.17"}),
    ("Nunu ADC vs Ziggs EUW Master 80 LP | Patch 26.15",
     {"role": "adc", "enemy": "Ziggs", "patch": "26.15", "rank": "Master", "lp": 80, "region": "EUW"}),
    ("Nunu ADC vs Sivir EUW Master 64 LP | Patch 26.15",
     {"role": "adc", "enemy": "Sivir"}),
    ("Nunu ADC vs Master Yi EUW Master 80 LP | Patch 26.15",
     {"role": "adc", "enemy": "MasterYi", "rank": "Master", "lp": 80}),
    ("❄️ Nunu Jungle vs Lee Sin — 5/2/11 (WIN) | EUW Master 64 LP | Patch 26.16",
     {"role": "jungle", "enemy": "LeeSin", "result": "win", "rank": "Master", "lp": 64, "region": "EUW", "patch": "26.16"}),
    ("Nunu Support vs Renata Glasc EUW Diamond 12 LP | Patch 26.15",
     {"role": "support", "enemy": "Renata", "rank": "Diamond"}),
    ("Nunu Top vs Dr. Mundo EUW Master 0 LP | Patch 26.15",
     {"role": "top", "enemy": "DrMundo", "lp": 0}),
    ("Nunu Mid vs Aurelion Sol EUW Grandmaster 402 LP | Patch 26.15",
     {"role": "mid", "enemy": "AurelionSol", "rank": "Grandmaster", "lp": 402}),
    ("Nunu ADC vs Kai'Sa EUW Master 33 LP | Patch 26.15",
     {"role": "adc", "enemy": "Kaisa"}),
    ("Nunu Bot vs Wukong EUW Master 10 LP | Patch 26.15",
     {"role": "adc", "enemy": "MonkeyKing"}),
    ("Nunu & Willump Jungle vs Nunu EUW Master 1 LP | Patch 26.15",
     {"role": "jungle", "enemy": "Nunu", "region": "EUW"}),
    ("nunu supp vs Thresh EUW Master 5 LP",
     {"role": "support", "enemy": "Thresh", "rank": "Master", "lp": 5}),
    ("Nunu Jgl vs Kha'Zix (WIN) | Patch 26.16",
     {"role": "jungle", "enemy": "Khazix", "result": "win", "patch": "26.16"}),
    ("Nunu Mid vs Twisted Fate EUW Master 77 LP | Patch 26.15",
     {"role": "mid", "enemy": "TwistedFate"}),
    ("Nunu Top vs K'Sante EUW Master 41 LP | Patch 26.15",
     {"role": "top", "enemy": "KSante"}),
    ("Nunu ADC vs Miss Fortune EUW Master 3 LP | Patch 26.15",
     {"role": "adc", "enemy": "MissFortune"}),
    # Séparateur collé au nom : les métadonnées après ne doivent pas se perdre
    ("Nunu ADC vs Ziggs, Master 80 LP | Patch 26.15",
     {"role": "adc", "enemy": "Ziggs", "rank": "Master", "lp": 80}),
    ("Nunu ADC vs Jinx [WIN] EUW Master 100 LP",
     {"role": "adc", "enemy": "Jinx", "result": "win", "region": "EUW", "rank": "Master", "lp": 100}),
    # Titre de série : le rang de l'OBJECTIF (« Unranked to Master ») ne doit
    # pas écraser le rang réel, qui est celui collé aux LP.
    ("Nunu Top vs Teemo | Unranked to Master : Gold 4 42lp | Patch 25.16",
     {"role": "top", "enemy": "Teemo", "rank": "Gold", "division": "4",
      "lp": 42, "patch": "25.16"}),
    ("Nunu Top vs Mordekaiser | Unranked to Master : Platinum 2 47lp | Patch 26.17",
     {"role": "top", "enemy": "Mordekaiser", "rank": "Platinum", "division": "2",
      "lp": 47, "patch": "26.17"}),
    ("Nunu Jungle vs Sett | Unranked to Master — Platinum II 88 LP",
     {"role": "jungle", "enemy": "Sett", "rank": "Platinum", "division": "2",
      "lp": 88}),
    # Objectif seul, sans rang réel : on garde l'objectif faute de mieux
    ("Nunu Top vs Garen | Unranked to Master | Patch 25.16",
     {"role": "top", "enemy": "Garen", "rank": "Master", "lp": None}),
    # Rang sans division : la division reste vide (Master et au-dessus)
    ("Nunu ADC vs Viktor EUW Master 122 LP",
     {"role": "adc", "enemy": "Viktor", "rank": "Master", "division": None,
      "lp": 122}),
    # Accents : orthographe FR d'un champion connu
    ("Nunu ADC vs Séraphine EUW Master 12 LP",
     {"role": "adc", "enemy": "Seraphine"}),
    # Fautes de frappe historiques : elles doivent rester sur la fiche
    # officielle, et ne jamais fabriquer un champion fantôme.
    ("Nunu Top vs Gankplank | Unranked to Master : Emerald 4 67lp | Patch 26.17",
     {"role": "top", "enemy": "Gangplank", "enemyName": "Gangplank"}),
    ("Nunu Top vs GankPlack | Unranked to Master : Emerald 4 67lp | Patch 26.17",
     {"role": "top", "enemy": "Gangplank", "enemyName": "Gangplank"}),
    # Champion inconnu de la base (futur champion) : deviné, pas ignoré
    ("Nunu ADC vs Zorblax EUW Master 12 LP | Patch 27.1",
     {"role": "adc", "enemy": "Zorblax", "rank": "Master"}),
    # Hors gabarit : ignorés
    ("Le pire fail de la semaine #3", None),
    ("Nunu ADC tier list Patch 26.15", None),
    ("Pourquoi Nunu ADC fonctionne — explication complète", None),
    ("GYN REPLAYS — présentation de la chaîne", None),
    # Faux matchups : la devinette ne doit pas fabriquer de champion fantôme
    ("Nunu ADC vs le monde entier — best of clips", None),
    ("Nunu ADC vs everyone: 5 games in Master", None),
    ("Nunu ADC vs ??? | Patch 26.15", None),
]


# Le climb passe par les 10 paliers : chacun doit être lu, avec sa division
# (absente à partir de Master, qui n'en a pas dans le jeu) et ses LP.
RANK_CASES = [
    (" EUW Iron 4 0 LP", ("Iron", "4", 0)),
    (" | Road to Master : Bronze III 12 LP", ("Bronze", "3", 12)),
    (" | Road to Master : Silver 1 60lp", ("Silver", "1", 60)),
    (" | Unranked to Master : Gold 4 42lp | Patch 25.16", ("Gold", "4", 42)),
    (" EUW Platinum 2 74 LP", ("Platinum", "2", 74)),
    (" EUW Platine 4 55 LP", ("Platinum", "4", 55)),
    (" Plat 3 20lp", ("Platinum", "3", 20)),
    (" EUW Emerald 2 31 LP", ("Emerald", "2", 31)),
    (" Emeraude IV 7 LP", ("Emerald", "4", 7)),
    (" Diamant 1 88 LP", ("Diamond", "1", 88)),
    (" EUW Master 122 LP", ("Master", None, 122)),
    (" Maitre 15 LP", ("Master", None, 15)),
    (" Grand Master 402 LP", ("Grandmaster", None, 402)),
    (" GM 350 LP", ("Grandmaster", None, 350)),
    (" EUW Challenger 1204 LP", ("Challenger", None, 1204)),
    # Objectif de serie sans rang reel : faute de mieux, on garde l'objectif
    (" | Unranked to Master | Patch 25.16", ("Master", None, None)),
    # Master n'a pas de division : le « 1 » de 100 n'en est pas une
    (" EUW Master 100 LP", ("Master", None, 100)),
    (" EUW Grandmaster 402 LP", ("Grandmaster", None, 402)),
]


def check_ranks():
    """Chaque palier a son cas : un titre en Bronze doit sortir Bronze."""
    failures = 0
    for rest, want in RANK_CASES:
        got = parse_rank(rest)
        ok = got == want
        if not ok:
            failures += 1
        print("{} rang {!r} -> {}{}".format(
            "OK " if ok else "FAIL", rest, got,
            "" if ok else " (attendu {})".format(want)))
    seen = {w[0] for _, w in RANK_CASES}
    for tier in RANK_ORDER:
        if tier not in seen:
            print("FAIL rang {} n'a aucun cas de test".format(tier))
            failures += 1
    print("\n{}/{} cas de rang passent".format(
        len(RANK_CASES) - failures, len(RANK_CASES)))
    return failures

YUNARA_DESC = """❄️ Nunu ADC vs Yunara — 7/3/9 (DEFEAT) | EUW Diamond 3 48 LP

🏆 Game ELO: Diamond 3 48 LP (EUW)

📊 Match detail:

Duration: 23:37 (Defeat by surrender)
Game ELO: Diamond 3 48 LP
ADC: Nunu & Willump vs Yunara
Region: EUW | Patch: 26.21

⏱️ Timeline:

00:00 Clip starts (game 00:25) — Nunu ADC vs Yunara
"""
RYZE_DESC = """❄️ Nunu mid into Ryze on EUW Master 843 LP: 14/3/2, ending with an enemy surrender at 15:45.

🏆 Game ELO: Master 843 LP (EUW)

Duration: 15:45 (enemy surrender, 4–0 vote)
Game ELO: Master 843 LP
Mid lane: Nunu & Willump vs Twisted Fate
Region: EUW | Patch: 26.21
"""
# Gabarit du monteur (27/11/2026) : liens en haut, ligne matchup plus bas.
MONTEUR_DESC = """🔥 Retrouve-moi partout ! 🔥

📺 Twitch : https://www.twitch.tv/gyn_lol

Nunu & Willump Mid vs Vladimir Master 447LP

#gyn #Nunu #Jungle #shorts
"""
MONTEUR_SANS_ROLE = MONTEUR_DESC.replace("Mid vs Vladimir Master ", "vs Vladimir ")
# Titres SANS matchup ni LP (gabarit depuis le 27/11/2026) : tout vient de
# la description, sauf le patch du titre.
DESC_CASES = [
    ("Nunu ADC Gameplay | Patch 26.23", YUNARA_DESC,
     {"role": "adc", "enemy": "Yunara", "rank": "Diamond", "division": "3",
      "lp": 48, "region": "EUW", "patch": "26.23", "result": None}),
    ("Je deviens fou en Master", RYZE_DESC,
     {"role": "mid", "enemy": "TwistedFate", "rank": "Master", "division": None,
      "lp": 843, "region": "EUW", "patch": "26.21", "result": None}),
    # La description prime sur le titre pour le matchup et les LP.
    ("Nunu Mid vs Ahri Master 10LP | Patch 26.22", RYZE_DESC,
     {"role": "mid", "enemy": "TwistedFate", "lp": 843, "patch": "26.22"}),
    # Description hors gabarit : repli sur le titre (anciennes vidéos).
    ("Nunu Top vs Jax Master 40LP | Patch 26.20", "Merci d'avoir regardé !",
     {"role": "top", "enemy": "Jax", "lp": 40, "patch": "26.20"}),
    ("JE FAIS COULER DU SANG EN SOLOQUEUE ! | Nunu & Willump vs Vladimir",
     MONTEUR_DESC,
     {"role": "mid", "enemy": "Vladimir", "rank": "Master", "lp": 447}),
    # Sans rôle nulle part : Mid par défaut.
    ("JE FAIS COULER DU SANG EN SOLOQUEUE ! | Nunu & Willump vs Vladimir",
     MONTEUR_SANS_ROLE, {"role": "mid", "enemy": "Vladimir", "lp": 447}),
    # LP seuls sur la ligne suivante, sans rang : Master.
    ("LE MATCHUP DE CON ! | Nunu & Willump vs Locke",
     "🔥 Retrouve-moi partout !\n\nNunu & Willump vs Locke\n507 LP\n\n#gyn #Jungle\n",
     {"role": "mid", "enemy": "Locke", "rank": "Master", "lp": 507}),
    # « LP : 597 LP » sur la ligne suivante (gabarit depuis le 19/12/2026).
    ("PERSONNE NE PEUT ALLER AUSSI VITE ! | Nunu & Willump vs Pantheon",
     "Retrouve-moi partout !\n\nNunu & Willump vs Pantheon\nLP : 597 LP\n\n#gyn\n",
     {"role": "mid", "enemy": "Pantheon", "rank": "Master", "lp": 597}),
    ("ACCROCHE ! | Nunu & Willump vs Pantheon",
     "Nunu & Willump vs Pantheon\nLP: 597\n",
     {"enemy": "Pantheon", "rank": "Master", "lp": 597}),
    # LP seulement dans le titre.
    ("JE SUIS CET HOMME ! | Nunu & Willump vs Akali (443 LP)",
     "Nunu & Willump vs Akali\n",
     {"enemy": "Akali", "rank": "Master", "lp": 443}),
    # Description recopiée d'une autre vidéo : le titre donne l'adversaire.
    ("UN EARLY CHILL ! | Nunu & Willump vs Kayle",
     "Nunu & Willump vs Ekko\n540 LP\n",
     {"enemy": "Kayle", "enemyName": "Kayle", "rank": "Master", "lp": 540}),
    # Un « Nunu vs X » dans la timeline n'est pas un matchup.
    ("Best-of du stream",
     "Stream du soir\n\n12:00 Nunu Mid vs Ahri — gros outplay\n",
     None),
]


PATCH_CASES = [
    # (date de publication, patch attendu) — table officielle Riot.
    ("2026-11-27", "26.23"),
    ("2026-11-18", "26.23"),   # jour de sortie : déjà le nouveau patch
    ("2026-11-17", "26.22"),
    ("2026-12-09", "26.24"),
    ("2026-01-08", "26.1"),
    ("2025-12-31", None),      # avant la table : rien
]


def check_patches():
    patches = load_json(PATCHES_PATH)["patches"]
    failures = 0
    for day, want in PATCH_CASES:
        got = patch_for_date(day, patches)
        ok = got == want
        failures += not ok
        print(f"{'OK ' if ok else 'FAIL'} patch {day} -> {got!r} (attendu {want!r})")
    for version, want in (("16.23.1", "26.23"), ("17.1.1", "27.1"), ("x", None)):
        got = ddragon_to_patch(version)
        ok = got == want
        failures += not ok
        print(f"{'OK ' if ok else 'FAIL'} ddragon {version} -> {got!r}")
    print(f"\n{len(PATCH_CASES) + 3 - failures}/{len(PATCH_CASES) + 3} cas de patch passent")
    return failures


def check_descriptions(index, names):
    failures = 0
    got = parse_video("x", MONTEUR_SANS_ROLE, index, names, "mid")
    ok = bool(got) and got["role"] == "mid" and got["enemy"] == "Vladimir" and got["lp"] == 447
    failures += not ok
    print(f"{'OK ' if ok else 'FAIL'} desc sans rôle + rôle donné -> {got and (got['role'], got['enemy'], got['lp'])}")
    for title, desc, want in DESC_CASES:
        got = parse_video(title, desc, index, names)
        if want is None:
            ok = got is None
        else:
            ok = got is not None and all(got.get(k) == v for k, v in want.items())
        if not ok:
            failures += 1
        print(f"{'OK ' if ok else 'FAIL'} desc {title!r} -> {got and (got['role'], got['enemy'], got['rank'], got['lp'], got['patch'], got['result'])}")
    print(f"\n{len(DESC_CASES) - failures}/{len(DESC_CASES)} cas de description passent")
    return failures


def main():
    title = "Nunu Top vs GankPlack | Unranked to Master : Emerald 4 67lp | Patch 26.17"
    assert canonicalize_title(title).startswith("Nunu Top vs Gangplank"), \
        "la normalisation du titre Gangplank a échoué"
    champs = load_json(CHAMPIONS_PATH)
    index = build_name_index(champs)
    names = display_names(champs)
    failures = 0
    for title, want in CASES:
        got = parse_title(title, index, names)
        if want is None:
            ok = got is None
            detail = "ignoré" if ok else f"parsé à tort : {got}"
        else:
            ok = got is not None
            bad = []
            if ok:
                for key, val in want.items():
                    if got.get(key) != val:
                        bad.append(f"{key}={got.get(key)!r} (attendu {val!r})")
                ok = not bad
            detail = ("ignoré à tort" if got is None
                      else ", ".join(bad) if bad
                      else f"{got['role']}/{got['enemy']}")
        mark = "OK " if ok else "FAIL"
        if not ok:
            failures += 1
        print(f"{mark} {title!r} -> {detail}")
    print(f"\n{len(CASES) - failures}/{len(CASES)} cas de titre passent")
    failures += check_ranks()
    failures += check_descriptions(index, names)
    failures += check_patches()
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
