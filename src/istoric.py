"""Istoricul conversiilor: salvare, incarcare si stergere.

Istoricul se pastreaza intr-un fisier JSON, pentru a nu se pierde la inchiderea
aplicatiei. Afisarea se face in gui.py

Cum functioneaza pe scurt:
- la pornire, fisierul JSON e citit in lista `intrari`;
- in timpul rularii se lucreaza doar pe lista din memorie;
- dupa fiecare modificare (adaugare / stergere), lista e rescrisa in fisier.
"""

import json
from datetime import datetime
from pathlib import Path

# Fisierul se pune langa acest script (src/istoric.json), indiferent din ce
# folder e pornita aplicatia. Path(__file__) e calea lui istoric.py, iar
# .with_name() inlocuieste doar numele fisierului din cale.
FISIER_IMPLICIT = Path(__file__).with_name("istoric.json")


class Istoric:
    def __init__(self, fisier=FISIER_IMPLICIT, max_intrari=200):
        self.fisier = Path(fisier)
        self.max_intrari = max_intrari
        # Lista cu conversiile, cele mai noi primele (pe pozitia 0).
        self.intrari = self._incarca()

    def _incarca(self):
        """Citeste istoricul din fisier. Daca nu se poate, porneste cu lista goala."""
        try:
            with open(self.fisier, encoding="utf-8") as f:
                date = json.load(f)
            return date if isinstance(date, list) else []
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return []

    def _salveaza(self):
        """Rescrie tot fisierul cu lista curenta din memorie."""
        try:
            with open(self.fisier, "w", encoding="utf-8") as f:
                # indent=2 -> fisierul e usor de citit de un om
                json.dump(self.intrari, f, indent=2)
        except OSError:
            pass  # daca nu se poate scrie pe disc, istoricul ramane doar in memorie

    def adauga(self, categorie, valoare, din_unit, in_unit, rezultat):
        """Adauga o conversie in istoric.

        Intoarce intrarea adaugata sau None daca era identica cu ultima salvata.
        """
        intrare = {
            "categorie": categorie,
            "valoare": valoare,
            "din": din_unit,
            "in": in_unit,
            "rezultat": rezultat,
            "data": datetime.now().strftime("%d.%m.%Y %H:%M"),
        }
        # Nu salvam de doua ori la rand exact aceeasi conversie.
        # - `self.intrari and ...` -> daca lista e goala, nu mai verificam
        # - all(...) e True doar daca TOATE cele 4 campuri sunt egale cu cele
        #   ale ultimei intrari. "data" nu se compara (difera mereu), iar
        #   "rezultat" rezulta oricum din celelalte.
        if self.intrari and all(self.intrari[0][k] == intrare[k] for k in ("categorie", "valoare", "din", "in")):
            return None
        # insert(0, ...) pune intrarea noua prima
        self.intrari.insert(0, intrare)
        # Taiem tot ce depaseste limita (cele mai vechi, de la coada listei).
        del self.intrari[self.max_intrari:]
        self._salveaza()
        return intrare

    def sterge_tot(self):
        """Goleste istoricul (si in memorie, si in fisier)."""
        self.intrari = []
        self._salveaza()

    def __len__(self):
        # Permite len(istoric) in loc de len(istoric.intrari).
        return len(self.intrari)
