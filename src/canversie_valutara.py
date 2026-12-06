import json
import os
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import math
from datetime import datetime
try:
    from .convert import Convert
except ImportError:
    from convert import Convert

# cache-ul (ultimul curs descarcat) sta langa aplicatie: src/curs_valutar.json
fisier_cache = os.path.join(os.path.dirname(os.path.abspath(__file__)), "curs_valutar.json")


class ValutaConvert(Convert):
    """
    Convertor valutar bazat pe cursuri obtinute prin API (fara API key).
    Mosteneste clasa Convert din convert.py pentru a pastra aceeasi structura
    cu restul categoriilor (lungime, masa, temperatura, volum, timp, viteza).

    Reper intern: RON (self.coef[moneda] = cati RON valoreaza 1 unitate din moneda).
    """

    VALUTE_POPULARE = [
        "RON", "EUR", "USD", "GBP", "CHF",
        "MDL", "BGN", "HUF", "PLN", "CAD", "AUD", "JPY"
    ]

    # Valori orientative de rezerva folosite doar daca aplicatia porneste
    # prima data complet offline si nu exista inca fisierul de cache local.
    CURSURI_FALLBACK = {
        "RON": 1.0,
        "EUR": 4.97,
        "USD": 4.60,
        "GBP": 5.85,
        "CHF": 5.20,
        "MDL": 0.26,
        "BGN": 2.54,
        "HUF": 0.0124,
        "PLN": 1.15,
        "CAD": 3.35,
        "AUD": 3.00,
        "JPY": 0.0305,
    }

    def __init__(self, actualizeaza_automat=True, timeout=5):
        super().__init__()
        self.timeout = timeout
        self.coef = {}
        self.data_curs = None
        self.sursa = None
        self.este_live = False

        if actualizeaza_automat:
            self.actualizeaza_cursuri()
        else:
            if not self._incarca_cache():
                self._seteaza_cursuri(
                    self.CURSURI_FALLBACK.copy(),
                    sursa="Fallback offline",
                    data_curs="necunoscuta",
                    este_live=False
                )

    def _valid_folder(self):
        # Ne asiguram ca folderul data exista inainte sa salvam cache-ul
        folder = os.path.dirname(fisier_cache)
        if folder and not os.path.exists(folder):
            os.makedirs(folder)

    def _seteaza_cursuri(self, coef_noi, sursa, data_curs, este_live):
        if not isinstance(coef_noi, dict):
            raise ValueError("Cursurile trebuie să fie furnizate sub forma unui dicționar.")

        coef_valid = {}
        for moneda, valoare in coef_noi.items():
            try:
                moneda_norm = str(moneda).strip().upper()
                valoare_float = float(valoare)
            except (TypeError, ValueError):
                continue
            if moneda_norm and math.isfinite(valoare_float) and valoare_float > 0:
                coef_valid[moneda_norm] = valoare_float

        coef_valid["RON"] = 1.0
        if len(coef_valid) < 2:
            raise ValueError("Nu există suficiente cursuri valutare valide.")

        self.coef = coef_valid
        self.unitati_valide = sorted(self.coef.keys())
        self.sursa = sursa
        self.data_curs = data_curs
        self.este_live = este_live

    def _salveaza_cache(self):
        try:
            self._valid_folder()
            date_cache = {
                "sursa": self.sursa,
                "data_curs": self.data_curs,
                "actualizat_local": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "coef": self.coef
            }
            with open(fisier_cache, "w", encoding="utf-8") as f:
                json.dump(date_cache, f, indent=4)
        except OSError:
            pass

    def _incarca_cache(self):
        if not os.path.exists(fisier_cache):
            return False
        try:
            with open(fisier_cache, "r", encoding="utf-8") as f:
                date_cache = json.load(f)
            if not isinstance(date_cache, dict):
                return False
            coef = date_cache.get("coef", {})
            if not isinstance(coef, dict) or "RON" not in coef:
                return False
            self._seteaza_cursuri(
                coef_noi=coef,
                sursa=f"Cache local ({date_cache.get('sursa', 'API')})",
                data_curs=date_cache.get("data_curs", "necunoscuta"),
                este_live=False
            )
            return True
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return False

    def _cerere_http(self, url):
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "ConvertorUnitati-PCLP/1.0"}
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as raspuns:
            return raspuns.read().decode("utf-8")

    def _preia_er_api(self):
        # API 1: ExchangeRate-API (open endpoint, fara cheie API, 160+ valute)
        url = "https://open.er-api.com/v6/latest/RON"
        date = json.loads(self._cerere_http(url))

        if not isinstance(date, dict) or date.get("result") != "success":
            raise RuntimeError("Raspuns invalid de la ExchangeRate-API.")
        if not isinstance(date.get("rates"), dict):
            raise RuntimeError("Raspuns invalid de la ExchangeRate-API.")

        coef = {"RON": 1.0}
        for moneda, rata in date["rates"].items():
            try:
                rata_float = float(rata)
            except (TypeError, ValueError):
                continue
            if math.isfinite(rata_float) and rata_float > 0:
                # API-ul da cate unitati din moneda = 1 RON, deci inversam pentru reper RON
                coef[str(moneda).strip().upper()] = 1.0 / rata_float

        data_curs = date.get("time_last_update_utc", datetime.now().strftime("%Y-%m-%d"))
        return coef, "ExchangeRate-API (open.er-api.com)", data_curs

    def _preia_frankfurter(self):
        # API 2 (rezerva): Frankfurter API (cursuri BCE, fara cheie API)
        url = "https://api.frankfurter.app/latest?from=RON"
        date = json.loads(self._cerere_http(url))

        if not isinstance(date, dict) or not isinstance(date.get("rates"), dict):
            raise RuntimeError("Raspuns invalid de la Frankfurter API.")

        coef = {"RON": 1.0}
        for moneda, rata in date["rates"].items():
            try:
                rata_float = float(rata)
            except (TypeError, ValueError):
                continue
            if math.isfinite(rata_float) and rata_float > 0:
                coef[str(moneda).strip().upper()] = 1.0 / rata_float

        data_curs = date.get("date", datetime.now().strftime("%Y-%m-%d"))
        return coef, "Frankfurter API (BCE)", data_curs

    def _preia_bnr(self):
        # API 3 (rezerva): Feed XML oficial BNR (curs oficial in RON)
        url = "https://www.bnr.ro/nbrfxrates.xml"
        xml_text = self._cerere_http(url)
        radacina = ET.fromstring(xml_text)

        coef = {"RON": 1.0}
        data_curs = datetime.now().strftime("%Y-%m-%d")

        for elem in radacina.iter():
            if elem.tag.endswith("Cube") and "date" in elem.attrib:
                data_curs = elem.attrib["date"]
            elif elem.tag.endswith("Rate") and "currency" in elem.attrib:
                moneda = elem.attrib["currency"].upper()
                try:
                    multiplicator = float(elem.attrib.get("multiplier", 1))
                    valoare_ron = float(elem.text.strip()) if elem.text else 0.0
                except (AttributeError, TypeError, ValueError):
                    continue
                if (math.isfinite(valoare_ron) and math.isfinite(multiplicator)
                        and valoare_ron > 0 and multiplicator > 0):
                    coef[moneda] = valoare_ron / multiplicator

        if len(coef) <= 1:
            raise RuntimeError("Nu s-au putut extrage cursurile din XML-ul BNR.")

        return coef, "BNR (bnr.ro)", data_curs

    def actualizeaza_cursuri(self):
        """
        Incearca sa preia cursul valutar la zi din API-uri publice (fara API key).
        Daca nu exista conexiune la internet, incarca ultimul cache salvat local.
        Returneaza True daca a actualizat live din API, False altfel.
        """
        surse_api = [
            self._preia_er_api,
            self._preia_frankfurter,
            self._preia_bnr,
        ]

        for preia in surse_api:
            try:
                coef, sursa, data_curs = preia()
                self._seteaza_cursuri(coef, sursa, data_curs, este_live=True)
                self._salveaza_cache()
                return True
            except (urllib.error.URLError, TimeoutError, OSError,
                    ValueError, ET.ParseError, RuntimeError):
                continue

        # Daca toate API-urile au esuat (ex: fara internet), folosim cache-ul local
        if self._incarca_cache():
            return False

        # Ultima varianta: cursuri implicite de rezerva
        self._seteaza_cursuri(
            self.CURSURI_FALLBACK.copy(),
            sursa="Fallback offline",
            data_curs="necunoscuta",
            este_live=False
        )
        return False

    def obtine_curs(self, din_val, in_val):
        """
        Returneaza cursul de schimb pentru 1 unitate din_val in in_val (4 zecimale).
        Util pentru afisarea cursului in interfata grafica (GUI).
        """
        din_norm = str(din_val).strip().upper()
        in_norm = str(in_val).strip().upper()
        self.valid(1, din_norm, in_norm)

        curs = self.coef[din_norm] / self.coef[in_norm]
        return round(curs, 4) if math.isfinite(curs) else 0.0

    def info_curs(self):
        """
        Returneaza metadate despre cursul incarcat curent (sursa, data, live/offline).
        """
        return {
            "sursa": self.sursa,
            "data_curs": self.data_curs,
            "este_live": self.este_live,
            "numar_valute": len(self.unitati_valide)
        }

    def converteste(self, val, din_val, in_val):
        din_norm = str(din_val).strip().upper()
        in_norm = str(in_val).strip().upper()

        val_float = self.valid(val, din_norm, in_norm)

        if not math.isfinite(val_float):
            raise ValueError("Suma trebuie să fie un număr finit.")

        if val_float < 0:
            raise ValueError("Suma nu poate fi negativă.")

        in_ron = val_float * self.coef[din_norm]
        rez = in_ron / self.coef[in_norm]

        return round(rez, 2)


if __name__ == "__main__":
    convertorVal = ValutaConvert()
    info = convertorVal.info_curs()

    print(f"Sursa curs: {info['sursa']} | Data: {info['data_curs']} | Live: {info['este_live']}")
    print(f"Total valute disponibile: {info['numar_valute']}\n")

    print("Teste ce ar trebui sa dea bine:")
    print("Curs 1 EUR in RON =", convertorVal.obtine_curs("EUR", "RON"))
    print("Test valuta: 100 EUR in RON =", convertorVal.converteste(100, "EUR", "RON"))
    print("Test valuta: 500 RON in USD =", convertorVal.converteste(500, "RON", "USD"))
    print("Test valuta: 50 GBP in EUR =", convertorVal.converteste(50, "gbp", "eur"))
    print("Test valuta: 1000 HUF in RON =", convertorVal.converteste(1000, "HUF", "RON"))

    # Teste ce n-ar trebui sa dea bine:
    # convertorVal.converteste(-100, "EUR", "RON")
    # convertorVal.converteste(100, "XYZ", "RON")
    # convertorVal.converteste("abc", "EUR", "RON")