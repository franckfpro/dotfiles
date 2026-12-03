#!/usr/bin/env python3
import json
import os
import re
import shutil
import subprocess
import time
from datetime import datetime

JOURS = [
    "lundi", "mardi", "mercredi", "jeudi",
    "vendredi", "samedi", "dimanche",
]
MOIS = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]


def commande(*args):
    try:
        return subprocess.check_output(
            args, text=True, stderr=subprocess.DEVNULL, timeout=1
        ).strip()
    except (FileNotFoundError, subprocess.SubprocessError):
        return ""


def batterie():
    try:
        for nom in os.listdir("/sys/class/power_supply"):
            dossier = f"/sys/class/power_supply/{nom}"

            with open(f"{dossier}/type", encoding="utf-8") as fichier:
                if fichier.read().strip() != "Battery":
                    continue

            with open(f"{dossier}/capacity", encoding="utf-8") as fichier:
                pourcentage = int(fichier.read().strip())

            # Temps restant estimé, si le noyau fournit les valeurs nécessaires.
            status = ""
            for fichier_nom in ("energy_now", "charge_now"):
                try:
                    with open(f"{dossier}/{fichier_nom}", encoding="utf-8") as f:
                        restant = int(f.read().strip())
                    rate_nom = "power_now" if fichier_nom == "energy_now" else "current_now"
                    with open(f"{dossier}/{rate_nom}", encoding="utf-8") as f:
                        debit = int(f.read().strip())

                    with open(f"{dossier}/status", encoding="utf-8") as f:
                        etat = f.read().strip().lower()

                    if debit > 0 and etat in ("discharging", "charging"):
                        minutes = round(restant / debit * 60)
                        heures, minutes = divmod(minutes, 60)
                        status = f" {heures:02d}:{minutes:02d}"
                    break
                except (OSError, ValueError):
                    continue

            return f"BAT {pourcentage}%{status}"
    except (OSError, ValueError):
        pass

    return "BAT --"


def volume():
    if not shutil.which("pactl"):
        return "VOL --"

    muet = commande("pactl", "get-sink-mute", "@DEFAULT_SINK@")
    if "yes" in muet:
        return "VOL muet"

    sortie = commande("pactl", "get-sink-volume", "@DEFAULT_SINK@")
    match = re.search(r"(\d+)%", sortie)
    return f"VOL {match.group(1)}%" if match else "VOL --"


def ligne():
    maintenant = datetime.now()
    date = (
        f"{JOURS[maintenant.weekday()]} "
        f"{maintenant.day:02d} {MOIS[maintenant.month - 1]} "
        f"{maintenant.year}"
    )
    heure = maintenant.strftime("%H:%M")

    return f"{batterie()} | {volume()} | {date} | {heure} |"


# Format de sortie attendu par swaybar.
print(json.dumps({"version": 1, "click_events": False}), flush=True)
print("[", flush=True)

premiere_ligne = True
while True:
    texte = ligne()
    prefixe = "" if premiere_ligne else ","
    print(prefixe + json.dumps([{"full_text": texte}], ensure_ascii=False), flush=True)
    premiere_ligne = False
    time.sleep(30)
