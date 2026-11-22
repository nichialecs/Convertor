"""Istoricul conversiilor: salvare, afisare si stergere.

Istoricul se pastreaza intr-un fisier JSON.
"""
import json
from datetime import datetime
from pathlib import Path

FISIER_IMPLICIT = Path(__file__).with_name("istoric.json")


class Istoric:
    def __init__(self, fisier=FISIER_IMPLICIT, max_intrari=200):
        self.fisier = Path(fisier)
        self.max_intrari = max_intrari
        self.intrari = self._incarca()

    def _incarca(self):
        try:
            with open(self.fisier, encoding="utf-8") as f:
                date = json.load(f)
            return date if isinstance(date, list) else []
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return []

    def _salveaza(self):
        try:
            with open(self.fisier, "w", encoding="utf-8") as f:
                json.dump(self.intrari, f, ensure_ascii=False, indent=2)
        except OSError:
            pass  # daca nu se poate scrie pe disc, istoricul ramane doar in memorie

    def adauga(self, categorie, valoare, din_unit, in_unit, rezultat):
        intrare = {
            "categorie": categorie,
            "valoare": valoare,
            "din": din_unit,
            "in": in_unit,
            "rezultat": rezultat,
            "data": datetime.now().strftime("%d.%m.%Y %H:%M"),
        }
        # nu salvam de doua ori la rand exact aceeasi conversie
        if self.intrari and all(self.intrari[0][k] == intrare[k] for k in ("categorie", "valoare", "din", "in")):
            return None
        self.intrari.insert(0, intrare)  # cele mai noi primele
        del self.intrari[self.max_intrari:]
        self._salveaza()
        return intrare

    def sterge_tot(self):
        self.intrari = []
        self._salveaza()

    def __len__(self):
        return len(self.intrari)
