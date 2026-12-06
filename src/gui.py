"""Interfata grafica a convertorului de unitati (customtkinter).

Logica de conversie este in convert.py (si canversie_valutara.py pentru valute),
iar istoricul in istoric.py.
Pentru a adauga o categorie noua (ex. Volum), se completeaza intrarea ei din
CATEGORII cu un obiect convertor care are `unitati_valide` si `converteste()`.
"""
import math
import threading
import tkinter
from datetime import datetime
from decimal import Decimal
from email.utils import parsedate_to_datetime
from pathlib import Path
from tkinter import font as tkfont
from tkinter import messagebox

import customtkinter as ctk

import favorites
from canversie_valutara import ValutaConvert
from convert import (LungimeConvert, MasaConvert, TemperaturaConvert, TimpConvert, VitezaConvert,
                     VolumConvert)
from istoric import Istoric

DIR = Path(__file__).parent

ctk.set_appearance_mode("System")  # porneste pe tema din Windows (luminoasa / intunecata)
ctk.set_default_color_theme(str(DIR / "gui_theme.json"))

# ---------------------------------------------------------------- culori
# fiecare culoare este (mod luminos, mod intunecat)
# Tema "Cozy": bej foarte deschis (aproape alb cald), accent turcoaz, burgundiu pentru
# erori si "Sterge tot"; modul intunecat e gri-carbune cald. Contrast text >= 4.5:1.
BG = ("#f8f4ee", "#171514")
SIDEBAR = ("#fdfbf8", "#1d1b19")
CARD = ("#ffffff", "#232020")
FIELD = ("#f3eee7", "#2c2826")
FIELD_HOVER = ("#ebe5db", "#35302d")
BORDER = ("#e9e2d8", "#38322e")
ACCENT = ("#0c7472", "#4fd1c5")
ACCENT_HOVER = ("#095c5b", "#7ee0d6")
ACCENT_SOFT = ("#e3f2ee", "#1d3533")
ON_ACCENT = ("#ffffff", "#10201e")
TEXT = ("#26221f", "#f2eee9")
MUTED = ("#675e57", "#b0a79e")
ERROR = ("#8c1c3a", "#e8899d")
SUCCESS = ("#2f6f3a", "#9ccc8b")
SINA_COMUTATOR = ("#e3dbd0", "#4a423c")  # sina comutatorului "Mod intunecat" cand e oprit


def potriveste_tema_ctk():
    """Widget-urile care nu primesc culori explicit (bara de derulare a istoricului, comutatorul)
    le iau din gui_theme.json (gri rece). Le potrivim cu paleta de mai sus."""
    tema = ctk.ThemeManager.theme
    tema["CTkScrollbar"]["button_color"] = BORDER
    tema["CTkScrollbar"]["button_hover_color"] = MUTED
    tema["CTkSwitch"]["fg_color"] = SINA_COMUTATOR
    # butonul: gri cald in modul luminos, deschis in cel intunecat, ca sa se vada pe sina
    tema["CTkSwitch"]["button_color"] = MUTED[0], TEXT[1]
    tema["CTkSwitch"]["button_hover_color"] = TEXT[0], "#ffffff"

# ---------------------------------------------------------------- categorii
# unitati: cod (cum il asteapta convert.py) -> (nume afisat, simbol)
MAX_CARACTERE = 12  # lungimea maxima a valorii introduse
# Sub aceasta latime a ferestrei, panoul de istoric se ascunde singur, altfel nu mai
# ramane loc pentru campul valorii (meniul + bara laterala + istoricul au latime fixa).
LATIME_CU_ISTORIC = 1100
# Lista de favorite creste cu fiecare favorit pana la ~4 randuri, apoi se deruleaza.
INALTIME_MAX_FAVORITE = 200

# implicit: perechea de unitati selectata cand deschizi categoria (din -> in)
# Ordinea unitatilor din meniuri e cea din `unitati_valide` din convert.py.
# Optional: "primele" = unitatile puse primele in meniu, "grila" = unitatile afisate in
# grila "In toate unitatile" (la valute ar fi altfel ~160 de casute), "zecimale" =
# precizia cu care rotunjeste convertorul (implicit 3), "zecimale_fixe" = cate zecimale se
# afiseaza mereu, si cand sunt zero (implicit: fara zerouri la coada).

# Numele valutelor populare; restul valutelor (din API) apar doar cu codul lor (ex. "AED").
NUME_VALUTE = {
    "RON": ("Leu românesc", "RON"), "EUR": ("Euro", "EUR"), "USD": ("Dolar american", "USD"),
    "GBP": ("Liră sterlină", "GBP"), "CHF": ("Franc elvețian", "CHF"), "MDL": ("Leu moldovenesc", "MDL"),
    "BGN": ("Leva bulgărească", "BGN"), "HUF": ("Forint maghiar", "HUF"), "PLN": ("Zlot polonez", "PLN"),
    "CAD": ("Dolar canadian", "CAD"), "AUD": ("Dolar australian", "AUD"), "JPY": ("Yen japonez", "JPY"),
}
CATEGORII = {
    "Curs valutar": {
        "badge": "€",
        # Pornim din cache-ul local (instant); cursul la zi se descarca in fundal la pornire.
        "convertor": ValutaConvert(actualizeaza_automat=False),
        "descriere": "Conversie la cursul curent, prin API",
        "implicit": ("EUR", "RON"),
        "unitati": NUME_VALUTE,
        "primele": ValutaConvert.VALUTE_POPULARE,
        "grila": ValutaConvert.VALUTE_POPULARE,
        "zecimale": 2,
        "zecimale_fixe": 2,  # sumele de bani se afiseaza mereu cu 2 zecimale (534.90 RON)
    },
    "Temperatură": {
        "badge": "°C",
        "convertor": TemperaturaConvert(),
        "descriere": "Conversie între grade Celsius, Fahrenheit și Kelvin",
        "implicit": ("C", "F"),
        "unitati": {"C": ("Celsius", "°C"), "F": ("Fahrenheit", "°F"), "K": ("Kelvin", "K")},
    },
    "Lungime": {
        "badge": "m",
        "convertor": LungimeConvert(),
        "descriere": "Sistem metric și imperial",
        "implicit": ("m", "cm"),
        "unitati": {
            "mm": ("Milimetru", "mm"), "cm": ("Centimetru", "cm"), "dm": ("Decimetru", "dm"),
            "m": ("Metru", "m"), "dam": ("Decametru", "dam"), "hm": ("Hectometru", "hm"),
            "km": ("Kilometru", "km"), "in": ("Inch", "in"), "ft": ("Picior", "ft"), "mi": ("Milă", "mi"),
        },
    },
    "Masă": {
        "badge": "kg",
        "convertor": MasaConvert(),
        "descriere": "Sistem metric și imperial",
        "implicit": ("kg", "g"),
        "unitati": {
            "mg": ("Miligram", "mg"), "cg": ("Centigram", "cg"), "dg": ("Decigram", "dg"),
            "g": ("Gram", "g"), "dag": ("Decagram", "dag"), "hg": ("Hectogram", "hg"),
            "kg": ("Kilogram", "kg"), "t": ("Tonă", "t"), "lb": ("Livră", "lb"), "oz": ("Uncie", "oz"),
        },
    },
    "Volum": {
        "badge": "L",
        "convertor": VolumConvert(),
        "descriere": "Litri și metri cubi, cu multiplii și submultiplii lor",
        "implicit": ("l", "ml"),
        "unitati": {
            "ml": ("Mililitru", "ml"), "cl": ("Centilitru", "cl"), "dl": ("Decilitru", "dl"),
            "l": ("Litru", "l"), "dal": ("Decalitru", "dal"), "hl": ("Hectolitru", "hl"),
            "kl": ("Kilolitru", "kl"), "cm3": ("Centimetru cub", "cm³"), "m3": ("Metru cub", "m³"),
        },
    },
    "Viteză": {
        "badge": "km/h",
        "convertor": VitezaConvert(),
        "descriere": "Metri pe secundă, kilometri pe oră și mile pe oră",
        "implicit": ("km/h", "m/s"),
        "unitati": {
            "m/s": ("Metri/secundă", "m/s"), "km/h": ("Kilometri/oră", "km/h"),
            "mph": ("Mile/oră", "mph"),
        },
    },
    "Timp": {
        "badge": "s",
        "convertor": TimpConvert(),
        "descriere": "De la milisecunde până la zile",
        "implicit": ("h", "min"),
        "unitati": {
            "ms": ("Milisecundă", "ms"), "s": ("Secundă", "s"), "min": ("Minut", "min"),
            "h": ("Oră", "h"), "zi": ("Zi", "zi"),
        },
    },
}


def formateaza(numar, zecimale_fixe=None):
    """1.500 -> '1.5', 2500.0 -> '2500', 1.2e+17 -> '120000000000000000' (fara notatia cu e).

    repr() da cele mai putine cifre care refac exact numarul, iar Decimal il scrie fara
    exponent; asa nu apar cifre "de zgomot" la numerele foarte mari (ex. ...0000016).
    """
    if numar is None:
        return "—"
    if zecimale_fixe is not None:  # ex. bani: mereu 2 zecimale (534.90, nu 534.9)
        text = format(Decimal(repr(round(float(numar), zecimale_fixe))), f".{zecimale_fixe}f")
        return text.lstrip("-") if float(text) == 0 else text  # fara "-0.00"
    text = format(Decimal(repr(round(float(numar), 6))), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def data_scurta(text):
    """Data cursului ca '23.11.2026', indiferent de API.

    API-urile dau data diferit: 'Mon, 23 Nov 2026 00:02:32 +0000' sau '2026-11-23'.
    """
    text = str(text)
    try:
        return parsedate_to_datetime(text).strftime("%d.%m.%Y")
    except (TypeError, ValueError, IndexError):
        pass
    try:
        return datetime.strptime(text[:10], "%Y-%m-%d").strftime("%d.%m.%Y")
    except ValueError:
        return text


def normalizeaza(text):
    """Accepta si virgula ca separator zecimal ('2,5' -> '2.5')."""
    return text.strip().replace(" ", "").replace(",", ".")


class ConverterGUI(ctk.CTk):
    def __init__(self):
        potriveste_tema_ctk()
        super().__init__(fg_color=BG)
        self.title("Convertor de unități")
        # continutul care nu incape se poate derula, deci fereastra poate fi mai mica
        self._dimensiune_si_centrare(1100, 720)
        self.minsize(900, 560)

        self.istoric = Istoric()
        self.categorie = None
        self.ultima_conversie = None  # (valoare, din, in, rezultat) daca e valida
        self.nav_items = {}
        self._status_job = None
        self._curs_in_actualizare = False
        self._curs_nou = None  # completat de firul care descarca cursul valutar

        self.f_titlu = ctk.CTkFont(size=26, weight="bold")
        self.f_mare = ctk.CTkFont(size=30, weight="bold")
        self.f_bold = ctk.CTkFont(size=14, weight="bold")
        self.f_normal = ctk.CTkFont(size=14)
        self.f_mic = ctk.CTkFont(size=12)
        self.f_eticheta = ctk.CTkFont(size=11, weight="bold")
        # fonturile rezultatului si ale grilei se micsoreaza cand numarul nu incape
        self.f_rezultat = ctk.CTkFont(size=30, weight="bold")
        self.f_grila = ctk.CTkFont(size=14, weight="bold")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._construieste_sidebar()
        self._construieste_continut()
        self._construieste_istoric()

        self.bind("<Return>", lambda e: self.salveaza_in_istoric())
        self.bind("<KP_Enter>", lambda e: self.salveaza_in_istoric())
        # Esc inchide lista de unitati, daca e deschisa; altfel goleste valoarea
        self.bind("<Escape>", lambda e: self._inchide_lista() or self.var_valoare.set(""))
        self.bind("<Configure>", self._la_redimensionare)
        # la fiecare schimbare luminos/intunecat (vezi _recoloreaza_fundaluri)
        ctk.AppearanceModeTracker.add(self._recoloreaza_fundaluri, self)

        self.selecteaza_categoria(next(iter(CATEGORII)))  # prima din lista (Curs valutar)
        self.actualizeaza_cursul()  # cursul valutar la zi se descarca in fundal

    def _dimensiune_si_centrare(self, latime, inaltime):
        """Deschide fereastra centrata pe ecran, micsorata daca ecranul e prea mic.

        customtkinter inmulteste latimea/inaltimea cu scalarea din Windows (125%, 150%),
        dar pozitia (x, y) o lasa in pixeli reali, de aceea le calculam separat.
        """
        scalare = ctk.ScalingTracker.get_window_scaling(self)
        ecran_w = self.winfo_screenwidth()
        ecran_h = self.winfo_screenheight() - 60  # loc pentru bara de activitati (taskbar)
        latime = min(latime, int(ecran_w / scalare))
        inaltime = min(inaltime, int(ecran_h / scalare) - 40)  # si pentru bara de titlu
        x = max(0, (ecran_w - int(latime * scalare)) // 2)
        y = max(0, (ecran_h - int(inaltime * scalare)) // 2 - 20)
        self.geometry(f"{latime}x{inaltime}+{x}+{y}")

    # ============================================================ sidebar
    def _construieste_sidebar(self):
        bara = ctk.CTkFrame(self, fg_color=SIDEBAR, corner_radius=0, width=230)
        bara.grid(row=0, column=0, sticky="nsw")
        bara.grid_propagate(False)
        bara.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(bara, text="Convertor", font=self.f_titlu, text_color=TEXT, anchor="w") \
            .grid(row=0, column=0, sticky="ew", padx=22, pady=(26, 0))
        ctk.CTkLabel(bara, text="Unități de măsură", font=self.f_mic, text_color=MUTED, anchor="w") \
            .grid(row=1, column=0, sticky="ew", padx=22, pady=(0, 22))

        ctk.CTkLabel(bara, text="CATEGORII", font=self.f_eticheta, text_color=MUTED, anchor="w") \
            .grid(row=2, column=0, sticky="ew", padx=22, pady=(0, 6))

        for i, nume in enumerate(CATEGORII):
            self._nav_item(bara, nume).grid(row=3 + i, column=0, sticky="ew", padx=12, pady=2)

        bara.grid_rowconfigure(3 + len(CATEGORII), weight=1)

        self.switch_tema = ctk.CTkSwitch(bara, text="Mod întunecat", font=self.f_mic, text_color=MUTED,
                                         progress_color=ACCENT, command=self._schimba_tema)
        if ctk.get_appearance_mode() == "Dark":  # comutatorul arata tema cu care a pornit
            self.switch_tema.select()
        self.switch_tema.grid(row=4 + len(CATEGORII), column=0, sticky="w", padx=22, pady=20)

    def _nav_item(self, parinte, nume):
        cat = CATEGORII[nume]
        activ = cat["convertor"] is not None

        # Fundalul textului e setat explicit (nu "transparent"): altfel customtkinter nu
        # redeseneaza mereu corect fundalul etichetei si ramane un dreptunghi in jurul textului.
        item = ctk.CTkFrame(parinte, fg_color=SIDEBAR, corner_radius=10, height=44)
        item.grid_columnconfigure(1, weight=1)

        badge = ctk.CTkLabel(item, text=cat["badge"], width=46, height=28, corner_radius=8,
                             fg_color=FIELD, text_color=TEXT if activ else MUTED, font=self.f_eticheta,
                             cursor="hand2")
        badge.grid(row=0, column=0, padx=(8, 10), pady=8)

        eticheta = ctk.CTkLabel(item, text=nume, anchor="w", font=self.f_normal, fg_color=SIDEBAR,
                                text_color=TEXT if activ else MUTED, cursor="hand2")
        eticheta.grid(row=0, column=1, sticky="ew")

        curand = None
        if not activ:
            curand = ctk.CTkLabel(item, text="curând", font=self.f_mic, fg_color=SIDEBAR, text_color=MUTED,
                                  cursor="hand2")
            curand.grid(row=0, column=2, padx=(0, 10))

        def la_click(_e=None):
            self.selecteaza_categoria(nume)

        # Mouse-ul trece des intre elementele interioare (badge, text), iar tkinter trimite
        # atunci Leave + Enter imediat unul dupa altul. Ca sa nu clipeasca, verificam putin
        # mai tarziu unde e de fapt cursorul, in loc sa reactionam la fiecare eveniment.
        def la_miscare(_e=None):
            self.after(15, self._actualizeaza_nav)

        for w in (item, *item.winfo_children()):
            w.bind("<Button-1>", la_click)
            w.bind("<Enter>", la_miscare)
            w.bind("<Leave>", la_miscare)

        self.nav_items[nume] = (item, badge, eticheta, curand, activ)
        self._nav_stare = getattr(self, "_nav_stare", {})
        return item

    def _cursor_peste(self, widget):
        try:
            sub = self.winfo_containing(*self.winfo_pointerxy())
        except (KeyError, ValueError):  # cursorul e peste o fereastra care nu e a noastra
            return False
        return sub is not None and (str(sub) + ".").startswith(str(widget) + ".")

    def _actualizeaza_nav(self):
        for nume, (item, badge, eticheta, curand, activ) in self.nav_items.items():
            if nume == self.categorie:
                stare = "selectat"
            else:
                stare = "hover" if self._cursor_peste(item) else "normal"
            # reconfiguram doar elementele care chiar si-au schimbat starea; altfel
            # toate categoriile s-ar redesena la fiecare click si s-ar vedea o palpaire
            if self._nav_stare.get(nume) == stare:
                continue
            self._nav_stare[nume] = stare
            selectat = stare == "selectat"
            fundal = {"selectat": ACCENT_SOFT, "hover": FIELD, "normal": SIDEBAR}[stare]
            item.configure(fg_color=fundal)
            badge.configure(fg_color=ACCENT if selectat else (BORDER if stare == "hover" else FIELD),
                            text_color=ON_ACCENT if selectat else (TEXT if activ else MUTED))
            eticheta.configure(fg_color=fundal, text_color=ACCENT if selectat else (TEXT if activ else MUTED))
            if curand is not None:
                curand.configure(fg_color=fundal)

    def _schimba_tema(self):
        ctk.set_appearance_mode("Dark" if self.switch_tema.get() else "Light")

    def _recoloreaza_fundaluri(self, _mod=None):
        """Bug customtkinter: fiecare widget are dedesubt un cadru Tk a carui culoare se seteaza
        doar la creare. Dupa trecerea in modul intunecat ramane deschis la culoare si se vede
        o clipa cand un widget se mareste (ex. titlul "Curs valutar" -> "Temperatura").
        Aici il recoloram la fiecare schimbare de mod (din comutator sau din Windows)."""
        de_vizitat = [self]
        while de_vizitat:
            widget = de_vizitat.pop()
            de_vizitat.extend(widget.winfo_children())
            if isinstance(widget, ctk.CTkBaseClass):
                try:
                    tkinter.Frame.configure(widget, bg=widget._apply_appearance_mode(widget._bg_color))
                except (tkinter.TclError, AttributeError):
                    pass

    # ============================================================ continut
    def _construieste_continut(self):
        zona = ctk.CTkFrame(self, fg_color="transparent")
        zona.grid(row=0, column=1, sticky="nsew", padx=28, pady=24)
        zona.grid_columnconfigure(0, weight=1)
        zona.grid_rowconfigure(1, weight=1)

        # antet
        antet = ctk.CTkFrame(zona, fg_color="transparent")
        antet.grid(row=0, column=0, sticky="ew", pady=(0, 18))
        antet.grid_columnconfigure(0, weight=1)
        self.lbl_titlu = ctk.CTkLabel(antet, text="", font=self.f_titlu, text_color=TEXT, anchor="w")
        self.lbl_titlu.grid(row=0, column=0, sticky="w")
        self.lbl_descriere = ctk.CTkLabel(antet, text="", font=self.f_normal, text_color=MUTED, anchor="w")
        self.lbl_descriere.grid(row=1, column=0, sticky="w")
        comutatoare = ctk.CTkFrame(antet, fg_color="transparent")
        comutatoare.grid(row=0, column=1, rowspan=2, sticky="e")

        # pagina se poate derula (scroll) daca fereastra e prea mica pentru continut
        self.pagina = ctk.CTkScrollableFrame(zona, fg_color="transparent", corner_radius=0,
                                             scrollbar_button_color=BORDER,
                                             scrollbar_button_hover_color=MUTED)
        self.pagina.grid(row=1, column=0, sticky="nsew")
        self.pagina.grid_columnconfigure(0, weight=1)
        self._scrollbar_automat(self.pagina)

        self.view_convertor = self._construieste_convertor(self.pagina)
        self.view_in_lucru = self._construieste_in_lucru(self.pagina)

        # Doua butoane mici care arata / ascund sectiunile din panoul din dreapta.
        # Se creeaza DUPA card: pe Windows, daca "★" e desenat inaintea lui "⏎" (de pe
        # butonul Salveaza), tkinter alege alt font pentru "⏎" si apare un dreptunghi.
        self.btn_sectiune = {}
        for i, (nume, text) in enumerate((("favorite", "★  Favorite"), ("istoric", "⧗  Istoric"))):
            btn = ctk.CTkButton(comutatoare, text=text, width=0, height=40, corner_radius=10, border_width=1,
                                font=self.f_normal, command=lambda n=nume: self.comuta_sectiune(n))
            btn.grid(row=0, column=i, padx=(0 if i == 0 else 8, 0))
            self.btn_sectiune[nume] = btn

    def _construieste_convertor(self, parinte):
        view = ctk.CTkFrame(parinte, fg_color="transparent")
        view.grid_columnconfigure(0, weight=1)

        # --- bara cu sursa cursului (doar pentru "Curs valutar")
        self.bara_curs = ctk.CTkFrame(view, fg_color=CARD, corner_radius=12, border_width=1,
                                      border_color=BORDER)
        self.bara_curs.grid_columnconfigure(1, weight=1)
        self.lbl_curs_punct = ctk.CTkLabel(self.bara_curs, text="●", font=self.f_mic, text_color=MUTED)
        self.lbl_curs_punct.grid(row=0, column=0, padx=(16, 6), pady=10)
        self.lbl_curs_info = ctk.CTkLabel(self.bara_curs, text="", font=self.f_mic, text_color=MUTED,
                                          anchor="w", justify="left")
        self.lbl_curs_info.grid(row=0, column=1, sticky="ew")
        self.btn_actualizeaza = ctk.CTkButton(self.bara_curs, text="↻  Actualizează cursul", height=32,
                                              corner_radius=8, fg_color=FIELD, hover_color=FIELD_HOVER,
                                              text_color=TEXT, font=self.f_mic,
                                              command=self.actualizeaza_cursul)
        self.btn_actualizeaza.grid(row=0, column=2, padx=10, pady=8)

        card = ctk.CTkFrame(view, fg_color=CARD, corner_radius=16, border_width=1, border_color=BORDER)
        card.grid(row=1, column=0, sticky="ew")
        card.grid_columnconfigure(0, weight=1)

        # --- DIN
        ctk.CTkLabel(card, text="DIN", font=self.f_eticheta, text_color=MUTED, anchor="w") \
            .grid(row=0, column=0, columnspan=2, sticky="w", padx=24, pady=(20, 6))
        self.var_valoare = ctk.StringVar()
        self.var_valoare.trace_add("write", lambda *_: self.recalculeaza())
        self.entry_valoare = ctk.CTkEntry(card, textvariable=self.var_valoare, height=60, font=self.f_mare,
                                          fg_color=FIELD, border_width=2, border_color=FIELD, text_color=TEXT,
                                          corner_radius=12, placeholder_text="0", validate="key",
                                          validatecommand=(self.register(self._lungime_ok), "%P"))
        self.entry_valoare.grid(row=1, column=0, sticky="ew", padx=(24, 10))
        self.entry_valoare.bind("<FocusIn>", lambda e: self.entry_valoare.configure(border_color=ACCENT))
        self.entry_valoare.bind("<FocusOut>", lambda e: self.entry_valoare.configure(border_color=FIELD))
        self.menu_din = self._meniu_unitati(card)
        self.menu_din.grid(row=1, column=1, padx=(0, 24))

        # --- buton inversare
        mijloc = ctk.CTkFrame(card, fg_color="transparent", height=50)
        mijloc.grid(row=2, column=0, columnspan=2, sticky="ew", padx=24)
        mijloc.grid_columnconfigure((0, 2), weight=1)
        ctk.CTkFrame(mijloc, height=1, fg_color=BORDER).grid(row=0, column=0, sticky="ew")
        ctk.CTkButton(mijloc, text="⇅", width=42, height=42, corner_radius=21, font=ctk.CTkFont(size=20),
                      fg_color=FIELD, hover_color=ACCENT_SOFT, text_color=ACCENT, border_width=1,
                      border_color=BORDER, command=self.inverseaza).grid(row=0, column=1, padx=12, pady=8)
        ctk.CTkFrame(mijloc, height=1, fg_color=BORDER).grid(row=0, column=2, sticky="ew")

        # --- IN
        ctk.CTkLabel(card, text="ÎN", font=self.f_eticheta, text_color=MUTED, anchor="w") \
            .grid(row=3, column=0, columnspan=2, sticky="w", padx=24, pady=(0, 6))
        cutie = ctk.CTkFrame(card, fg_color=ACCENT_SOFT, corner_radius=12, height=60)
        cutie.grid(row=4, column=0, sticky="ew", padx=(24, 10))
        cutie.grid_propagate(False)
        cutie.grid_columnconfigure(0, weight=1)
        cutie.grid_rowconfigure(0, weight=1)
        self.lbl_rezultat = ctk.CTkLabel(cutie, text="—", font=self.f_rezultat, text_color=ACCENT, anchor="w")
        self.lbl_rezultat.grid(row=0, column=0, sticky="ew", padx=14)
        self.cutie_rezultat = cutie
        cutie.bind("<Configure>", lambda e: self._potriveste_fonturi())
        self.menu_in = self._meniu_unitati(card)
        self.menu_in.grid(row=4, column=1, padx=(0, 24))

        # --- stare + actiuni
        self.lbl_stare = ctk.CTkLabel(card, text="", font=self.f_mic, text_color=MUTED, anchor="w",
                                      justify="left", wraplength=520)
        self.lbl_stare.grid(row=5, column=0, columnspan=2, sticky="ew", padx=24, pady=(10, 0))

        actiuni = ctk.CTkFrame(card, fg_color="transparent")
        actiuni.grid(row=6, column=0, columnspan=2, sticky="ew", padx=24, pady=(12, 22))
        self.btn_salveaza = ctk.CTkButton(actiuni, text="Salvează în istoric  ⏎", height=40, corner_radius=10,
                                          fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ON_ACCENT,
                                          font=self.f_bold, command=self.salveaza_in_istoric)
        self.btn_salveaza.pack(side="left")
        # "Salveaza" e actiunea principala (plin, accent); celelalte doua au acelasi stil secundar
        secundar = dict(height=40, corner_radius=10, border_width=0, fg_color=FIELD, hover_color=FIELD_HOVER,
                        text_color=TEXT, font=self.f_normal)
        ctk.CTkButton(actiuni, text="Copiază rezultatul", command=self.copiaza_rezultat, **secundar) \
            .pack(side="left", padx=10)
        # Favorite: salveaza perechea de unitati curenta (extensia lui Nechitescu Alexandru /
        # Holbea Gabriela, favorites.py). Al doilea click o scoate din favorite.
        self.btn_favorit = ctk.CTkButton(actiuni, text="☆  Favorit", width=120, command=self.comuta_favorit,
                                         **secundar)
        self.btn_favorit.pack(side="left")

        # --- toate unitatile
        self.lbl_toate = ctk.CTkLabel(view, text="ÎN TOATE UNITĂȚILE", font=self.f_eticheta, text_color=MUTED,
                                      anchor="w")
        self.lbl_toate.grid(row=2, column=0, sticky="w", pady=(22, 8))
        self.grila_unitati = ctk.CTkFrame(view, fg_color="transparent")
        self.grila_unitati.grid(row=3, column=0, sticky="ew")
        self.grila_unitati.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="col")
        self.grila_unitati.bind("<Configure>", lambda e: self._potriveste_fonturi())
        self.celule_unitati = {}
        return view

    def _scrollbar_automat(self, cadru):
        """Bara de derulare a unui CTkScrollableFrame apare doar cand continutul nu incape."""
        canvas = cadru._parent_canvas

        def verifica():
            zona = canvas.bbox("all")
            if zona is None or zona[3] - zona[1] <= canvas.winfo_height():
                cadru._scrollbar.grid_remove()
                canvas.yview_moveto(0)
            else:
                cadru._scrollbar.grid()

        cadru.bind("<Configure>", lambda e: self.after_idle(verifica), add="+")
        canvas.bind("<Configure>", lambda e: self.after_idle(verifica), add="+")

    def _sageata_meniu(self, meniu):
        """Inlocuieste sageata meniului cu o linie desenata (cea din fontul customtkinter
        iese deformata la marimea asta). Se redeseneaza odata cu meniul (resize, schimbare tema)."""
        deseneaza_original = meniu._draw

        def deseneaza(no_color_updates=False):
            deseneaza_original(no_color_updates)
            c = meniu._canvas
            c.itemconfigure("dropdown_arrow", state="hidden")
            s = meniu._apply_widget_scaling
            x = s(meniu._current_width - meniu._current_height / 2)
            y = s(meniu._current_height / 2)
            l, h = s(5), s(3)  # jumatate din latimea sagetii, jumatate din inaltime
            if not c.find_withtag("sageata"):
                c.create_line(0, 0, 0, 0, tags="sageata", capstyle="round", joinstyle="round")
            c.coords("sageata", x - l, y - h, x, y + h, x + l, y - h)
            c.itemconfigure("sageata", width=max(1, s(2)), fill=meniu._apply_appearance_mode(MUTED))
            c.tag_raise("sageata")

        meniu._draw = deseneaza
        deseneaza()

    def _lungime_ok(self, text_nou):
        """Apelata de tkinter la fiecare tasta/lipire: refuza textul daca devine prea lung."""
        if len(text_nou) <= MAX_CARACTERE:
            return True
        self.bell()
        self.arata_stare(f"Valoarea poate avea maxim {MAX_CARACTERE} caractere.", ERROR)
        return False

    def _meniu_unitati(self, parinte):
        meniu = ctk.CTkOptionMenu(parinte, values=["—"], width=220, height=60, corner_radius=12,
                                  fg_color=FIELD, button_color=FIELD, button_hover_color=FIELD_HOVER,
                                  text_color=TEXT, font=self.f_bold, dropdown_font=self.f_normal,
                                  dynamic_resizing=False, command=lambda _: self.recalculeaza())
        self._sageata_meniu(meniu)
        # lista implicita e un meniu nativ Windows (colturi drepte, culori gri); o inlocuim cu a noastra
        meniu._open_dropdown_menu = lambda: self._deschide_lista(meniu)
        return meniu

    # ------------------------------------------------------------ lista meniurilor de unitati
    # O fereastra fara bara de titlu, cu un cadru rotunjit in culorile aplicatiei. Colturile
    # rotunjite merg pentru ca fundalul ferestrei e o culoare "cheie" pe care Windows o face
    # transparenta (-transparentcolor). Lista se construieste o data si se refoloseste.
    RAND_LISTA = 36       # inaltimea unui rand (buton 32 + 2x2 spatiu)
    RANDURI_VIZIBILE = 8  # peste atatea randuri, lista se deruleaza

    def _culoare_cheie(self):
        """O culoare aproape identica cu CARD (marginile rotunjite se amesteca cu ea), dar
        diferita de orice culoare din lista, ca doar colturile sa devina transparente."""
        culoare = CARD[1 if ctk.get_appearance_mode() == "Dark" else 0].lstrip("#")
        r, g, b = (int(culoare[i:i + 2], 16) for i in (0, 2, 4))
        b = b - 1 if b > 0 else 1
        return f"#{r:02x}{g:02x}{b:02x}"

    def _construieste_lista(self, meniu, valori):
        fereastra = tkinter.Toplevel(self)
        fereastra.withdraw()
        fereastra.overrideredirect(True)  # fara bara de titlu si margini
        fereastra.transient(self)  # sta deasupra aplicatiei, dar nu si peste alte programe
        cadru = ctk.CTkFrame(fereastra, fg_color=CARD, corner_radius=12, border_width=1, border_color=BORDER)
        cadru.pack(fill="both", expand=True)
        lista = ctk.CTkScrollableFrame(cadru, fg_color="transparent", corner_radius=0,
                                       width=meniu.cget("width") - 24,
                                       height=min(len(valori), self.RANDURI_VIZIBILE) * self.RAND_LISTA,
                                       scrollbar_button_color=BORDER, scrollbar_button_hover_color=MUTED)
        lista.pack(fill="both", expand=True, padx=6, pady=6)
        lista.grid_columnconfigure(0, weight=1)
        self._scrollbar_automat(lista)
        butoane = {}
        for i, valoare in enumerate(valori):
            buton = ctk.CTkButton(lista, text=valoare, anchor="w", height=32, corner_radius=8,
                                  fg_color="transparent", hover_color=FIELD_HOVER, text_color=TEXT,
                                  font=self.f_normal, command=lambda v=valoare: self._alege_din_lista(meniu, v))
            buton.grid(row=i, column=0, sticky="ew", pady=2)
            butoane[valoare] = buton
        meniu._lista = dict(fereastra=fereastra, cadru=cadru, lista=lista, butoane=butoane, valori=valori,
                            selectat=None)
        if not getattr(self, "_lista_legata", False):
            # click oriunde in aplicatie: daca nu e in lista deschisa sau pe meniul ei, o inchidem
            self.bind_all("<Button-1>", self._click_in_afara_listei, add="+")
            # fereastra mutata, redimensionata sau minimizata
            self.bind("<Configure>", lambda e: e.widget is self and self._inchide_lista(), add="+")
            self.bind("<Unmap>", lambda e: self._inchide_lista(), add="+")
            self._lista_legata = True

    def _deschide_lista(self, meniu):
        if getattr(self, "_meniu_deschis", None) is meniu:
            self._inchide_lista()  # al doilea click pe meniu inchide lista
            return
        self._inchide_lista()  # lista celuilalt meniu, daca e deschisa
        valori = list(meniu.cget("values"))
        date = getattr(meniu, "_lista", None)
        if date is None or date["valori"] != valori:
            if date is not None:
                date["fereastra"].destroy()
            self._construieste_lista(meniu, valori)
            date = meniu._lista
        fereastra = date["fereastra"]

        cheie = self._culoare_cheie()
        fereastra.configure(bg=cheie)
        fereastra.attributes("-transparentcolor", cheie)
        date["cadru"].configure(bg_color=cheie)

        # randul ales acum e evidentiat in culoarea de accent
        curent = meniu.get()
        if date["selectat"] in date["butoane"]:
            date["butoane"][date["selectat"]].configure(fg_color="transparent", text_color=TEXT)
        if curent in date["butoane"]:
            date["butoane"][curent].configure(fg_color=ACCENT_SOFT, text_color=ACCENT)
        date["selectat"] = curent

        # sub meniu; daca nu incape pe ecran, deasupra lui
        scalare = ctk.ScalingTracker.get_widget_scaling(self)
        inaltime = round((min(len(valori), self.RANDURI_VIZIBILE) * self.RAND_LISTA + 14) * scalare)
        x = meniu.winfo_rootx()
        y = meniu.winfo_rooty() + meniu.winfo_height() + round(4 * scalare)
        if y + inaltime > self.winfo_screenheight() - 40:
            y = meniu.winfo_rooty() - inaltime - round(4 * scalare)
        fereastra.geometry(f"+{x}+{y}")
        fereastra.deiconify()
        fereastra.lift()
        self._meniu_deschis = meniu

        # derulam lista ca randul ales sa se vada (la valute sunt ~160 de randuri)
        if curent in valori and len(valori) > self.RANDURI_VIZIBILE:
            date["lista"]._parent_canvas.yview_moveto(max(0, valori.index(curent) - 3) / len(valori))

    def _inchide_lista(self):
        meniu = getattr(self, "_meniu_deschis", None)
        if meniu is None:
            return False
        meniu._lista["fereastra"].withdraw()
        self._meniu_deschis = None
        return True

    def _click_in_afara_listei(self, event):
        meniu = getattr(self, "_meniu_deschis", None)
        if meniu is None:
            return
        tinta = str(event.widget)
        if tinta.startswith(str(meniu._lista["fereastra"])) or tinta.startswith(str(meniu)):
            return  # click in lista (alegere) sau pe meniu (il trateaza _deschide_lista)
        self._inchide_lista()

    def _alege_din_lista(self, meniu, valoare):
        self._inchide_lista()
        meniu.set(valoare)
        if meniu._command is not None:
            meniu._command(valoare)
        self.entry_valoare.focus_set()

    def _construieste_in_lucru(self, parinte):
        view = ctk.CTkFrame(parinte, fg_color=CARD, corner_radius=16, border_width=1, border_color=BORDER)
        view.grid_columnconfigure(0, weight=1)
        self.lbl_lucru_badge = ctk.CTkLabel(view, text="", width=84, height=84, corner_radius=20,
                                            fg_color=ACCENT_SOFT, text_color=ACCENT,
                                            font=ctk.CTkFont(size=24, weight="bold"))
        self.lbl_lucru_badge.grid(row=0, column=0, pady=(60, 18))
        ctk.CTkLabel(view, text="În lucru", font=self.f_titlu, text_color=TEXT).grid(row=1, column=0)
        self.lbl_lucru_text = ctk.CTkLabel(view, text="", font=self.f_normal, text_color=MUTED,
                                           wraplength=420, justify="center")
        self.lbl_lucru_text.grid(row=2, column=0, padx=30, pady=(6, 60))
        return view

    # ============================================================ istoric (panou)
    def _construieste_istoric(self):
        """Panoul din dreapta: Favorite (sus) si Istoric (jos, se deruleaza)."""
        self.panou_istoric = ctk.CTkFrame(self, fg_color=SIDEBAR, corner_radius=0, width=310)
        self.panou_istoric.grid(row=0, column=2, sticky="nse")
        self.panou_istoric.grid_propagate(False)
        self.panou_istoric.grid_columnconfigure(0, weight=1)

        # --- favorite (lista se deruleaza cand sunt multe, ca sa ramana loc si pentru istoric)
        self.antet_fav = ctk.CTkFrame(self.panou_istoric, fg_color="transparent")
        self.antet_fav.grid(row=0, column=0, sticky="ew", padx=18, pady=(26, 8))
        ctk.CTkLabel(self.antet_fav, text="Favorite", font=ctk.CTkFont(size=20, weight="bold"), text_color=TEXT,
                     anchor="w").grid(row=0, column=0, sticky="w")
        self.lista_favorite = ctk.CTkScrollableFrame(self.panou_istoric, fg_color="transparent", height=40,
                                                     scrollbar_button_color=BORDER,
                                                     scrollbar_button_hover_color=MUTED)
        self.lista_favorite.grid(row=1, column=0, sticky="nsew", padx=8)
        self.lista_favorite.grid_columnconfigure(0, weight=1)
        self._scrollbar_automat(self.lista_favorite)
        # cadrul interior isi schimba inaltimea cand se adauga / sterg favorite
        self.lista_favorite.bind("<Configure>", lambda e: self._inaltime_favorite(), add="+")

        self.separator_panou = ctk.CTkFrame(self.panou_istoric, height=1, fg_color=BORDER)
        self.separator_panou.grid(row=2, column=0, sticky="ew", padx=18, pady=(16, 0))

        # --- istoric
        antet = ctk.CTkFrame(self.panou_istoric, fg_color="transparent")
        antet.grid(row=3, column=0, sticky="ew", padx=18, pady=(16, 10))
        self.antet_istoric = antet
        antet.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(antet, text="Istoric", font=ctk.CTkFont(size=20, weight="bold"), text_color=TEXT,
                     anchor="w").grid(row=0, column=0, sticky="w")
        self.lbl_nr_istoric = ctk.CTkLabel(antet, text="", font=self.f_mic, text_color=MUTED, anchor="w")
        self.lbl_nr_istoric.grid(row=1, column=0, sticky="w")
        self.btn_sterge = ctk.CTkButton(antet, text="Șterge tot", width=90, height=32, corner_radius=8,
                                        fg_color="transparent", hover_color=FIELD, text_color=ERROR,
                                        font=self.f_mic, command=self.sterge_istoric)
        self.btn_sterge.grid(row=0, column=1, rowspan=2, sticky="e")

        self.lista_istoric = ctk.CTkScrollableFrame(self.panou_istoric, fg_color="transparent")
        self.lista_istoric.grid(row=4, column=0, sticky="nsew", padx=8, pady=(0, 12))
        self.lista_istoric.grid_columnconfigure(0, weight=1)
        self._scrollbar_automat(self.lista_istoric)

        self.lbl_istoric_gol = ctk.CTkLabel(self.lista_istoric, text="Nicio conversie salvată încă.\n\n"
                                            "Apasă Enter după o conversie\npentru a o salva aici.",
                                            font=self.f_mic, text_color=MUTED, justify="center")
        # ce sectiuni a ales utilizatorul sa vada; in fereastra ingusta panoul e ascuns oricum
        self.sectiuni = {"favorite": True, "istoric": True}
        self._ingusta = None  # ultima stare (fereastra sub LATIME_CU_ISTORIC), ca sa nu refacem la fiecare resize
        self._reconstruieste_favorite()
        self._reconstruieste_istoric()
        self._aplica_panou()

    def _element_istoric(self, intrare):
        cat = CATEGORII.get(intrare["categorie"], {})
        unitati = cat.get("unitati", {})
        simbol = lambda cod: unitati.get(cod, (cod, cod))[1]

        item = ctk.CTkFrame(self.lista_istoric, fg_color=CARD, corner_radius=10, border_width=1,
                            border_color=BORDER)
        item.grid_columnconfigure(0, weight=1)
        sus = f"{formateaza(float(intrare['valoare']))} {simbol(intrare['din'])}  →  " \
              f"{formateaza(intrare['rezultat'], cat.get('zecimale_fixe'))} {simbol(intrare['in'])}"
        ctk.CTkLabel(item, text=sus, font=self.f_bold, text_color=TEXT, anchor="w", justify="left",
                     wraplength=240, cursor="hand2") \
            .grid(row=0, column=0, sticky="ew", padx=12, pady=(9, 0))
        ctk.CTkLabel(item, text=f"{intrare['categorie']}  ·  {intrare['data']}", font=self.f_mic,
                     text_color=MUTED, anchor="w", cursor="hand2") \
            .grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 9))

        for w in (item, *item.winfo_children()):
            w.bind("<Button-1>", lambda e: self.restaureaza(intrare))
            w.bind("<Enter>", lambda e: item.configure(border_color=ACCENT))
            w.bind("<Leave>", lambda e: item.configure(border_color=BORDER))
        return item

    def _reconstruieste_istoric(self):
        for w in self.lista_istoric.winfo_children():
            if w is not self.lbl_istoric_gol:
                w.destroy()
        self.lbl_istoric_gol.grid_forget()
        if not self.istoric.intrari:
            self.lbl_istoric_gol.grid(row=0, column=0, pady=40)
        for i, intrare in enumerate(self.istoric.intrari):
            self._element_istoric(intrare).grid(row=i, column=0, sticky="ew", padx=4, pady=4)
        self._actualizeaza_nr_istoric()

    def _actualizeaza_nr_istoric(self):
        n = len(self.istoric)
        self.lbl_nr_istoric.configure(text="gol" if n == 0 else f"{n} conversi{'e' if n == 1 else 'i'}")
        self.btn_sterge.configure(state="normal" if n else "disabled")

    def _latime_logica(self):
        """Latimea ferestrei in unitatile din cod (fara scalarea din Windows)."""
        return self.winfo_width() / ctk.ScalingTracker.get_window_scaling(self)

    def _fereastra_ingusta(self):
        latime = self._latime_logica()
        return 1 < latime < LATIME_CU_ISTORIC  # 1 = fereastra inca neafisata (la pornire)

    def _aplica_panou(self):
        """Arata/ascunde panoul si sectiunile lui dupa self.sectiuni si latimea ferestrei."""
        fav, ist = self.sectiuni["favorite"], self.sectiuni["istoric"]
        ingusta = self._fereastra_ingusta()
        self._ingusta = ingusta

        for w in (self.antet_fav, self.lista_favorite):
            w.grid() if fav else w.grid_remove()
        if ist:  # (grid_configure ar re-afisa un widget ascuns, de aceea doar cand e vizibil)
            self.antet_istoric.grid_configure(pady=(16 if fav else 26, 10))
        for w in (self.antet_istoric, self.lista_istoric):
            w.grid() if ist else w.grid_remove()
        self.separator_panou.grid() if fav and ist else self.separator_panou.grid_remove()
        # istoricul ia inaltimea ramasa; daca e ascuns, o iau favoritele
        self.panou_istoric.grid_rowconfigure(1, weight=0 if ist else 1)
        self.panou_istoric.grid_rowconfigure(4, weight=1 if ist else 0)

        panou_vizibil = (fav or ist) and not ingusta
        self.panou_istoric.grid() if panou_vizibil else self.panou_istoric.grid_remove()
        for nume, btn in self.btn_sectiune.items():
            activ = panou_vizibil and self.sectiuni[nume]
            btn.configure(fg_color=ACCENT_SOFT if activ else CARD, hover_color=ACCENT_SOFT if activ else FIELD_HOVER,
                          text_color=ACCENT if activ else MUTED, border_color=ACCENT if activ else BORDER)

    def comuta_sectiune(self, nume):
        """Butoanele ★ / ⧗ din antet: arata sau ascund favoritele / istoricul."""
        if self._fereastra_ingusta():
            # panoul nu incape: largim fereastra si aratam sectiunea apasata
            # (panoul apare din _la_redimensionare, cand fereastra chiar a trecut pragul)
            self.sectiuni[nume] = True
            scalare = ctk.ScalingTracker.get_window_scaling(self)
            self.geometry(f"{LATIME_CU_ISTORIC}x{int(self.winfo_height() / scalare)}")
            return
        self.sectiuni[nume] = not self.sectiuni[nume]
        self._aplica_panou()

    def _arata_sectiunea(self, nume):
        """Deschide sectiunea dupa o salvare, doar daca fereastra e destul de lata."""
        if not self.sectiuni[nume] and not self._fereastra_ingusta():
            self.sectiuni[nume] = True
            self._aplica_panou()

    # ============================================================ favorite
    @staticmethod
    def _citeste_favorite():
        """Favoritele din favorites.py ({nume: {categorie, din, in}}); {} daca fisierul e stricat."""
        try:
            return favorites.citeste()
        except (OSError, ValueError):
            return {}

    def _favorit_curent(self):
        """Numele favoritului pentru perechea de unitati afisata acum, sau None."""
        if self.categorie is None or CATEGORII[self.categorie]["convertor"] is None:
            return None
        din_u, in_u = self._cod(self.menu_din.get()), self._cod(self.menu_in.get())
        for nume, fav in self._citeste_favorite().items():
            if (fav.get("categorie"), fav.get("din"), fav.get("in")) == (self.categorie, din_u, in_u):
                return nume
        return None

    def comuta_favorit(self):
        """Butonul din card: adauga perechea curenta la favorite sau o scoate, daca era deja."""
        nume = self._favorit_curent()
        try:
            if nume is not None:
                favorites.sterge_favorit(nume)
                self.arata_stare("Scos din favorite.", MUTED)
            else:
                din_u, in_u = self._cod(self.menu_din.get()), self._cod(self.menu_in.get())
                favorites.adauga_favorit(f"{self.categorie}: {din_u} → {in_u}", self.categorie, din_u, in_u)
                self.arata_stare("★  Adăugat la favorite", SUCCESS)
                self._arata_sectiunea("favorite")
        except OSError:
            self.arata_stare("Favoritele nu au putut fi salvate pe disc.", ERROR)
        self._reconstruieste_favorite()

    def _sterge_favorit(self, nume):
        try:
            favorites.sterge_favorit(nume)
        except OSError:
            self.arata_stare("Favoritele nu au putut fi salvate pe disc.", ERROR)
        self._reconstruieste_favorite()

    def aplica_favorit(self, fav):
        """Deschide categoria favoritului cu perechea lui de unitati (valoarea introdusa ramane)."""
        if fav.get("categorie") not in CATEGORII:
            return
        self.selecteaza_categoria(fav["categorie"])
        valide = CATEGORII[self.categorie]["convertor"].unitati_valide
        if fav.get("din") in valide and fav.get("in") in valide:
            self.menu_din.set(self._eticheta(fav["din"]))
            self.menu_in.set(self._eticheta(fav["in"]))
        self.recalculeaza()
        self.entry_valoare.focus_set()

    def _element_favorit(self, nume, fav):
        unitati = CATEGORII.get(fav.get("categorie"), {}).get("unitati", {})
        simbol = lambda cod: unitati.get(cod, (cod, cod))[1]

        item = ctk.CTkFrame(self.lista_favorite, fg_color=CARD, corner_radius=10, border_width=1,
                            border_color=BORDER)
        item.grid_columnconfigure(1, weight=1)
        pereche = ctk.CTkLabel(item, text=f"{simbol(fav.get('din'))}  →  {simbol(fav.get('in'))}",
                               font=self.f_bold, text_color=TEXT, anchor="w", cursor="hand2")
        pereche.grid(row=0, column=0, sticky="w", padx=(12, 8), pady=8)
        categorie = ctk.CTkLabel(item, text=str(fav.get("categorie", "")), font=self.f_mic, text_color=MUTED,
                                 anchor="w", cursor="hand2")
        categorie.grid(row=0, column=1, sticky="ew")
        ctk.CTkButton(item, text="✕", width=28, height=28, corner_radius=8, fg_color="transparent",
                      hover_color=FIELD, text_color=MUTED, font=self.f_mic,
                      command=lambda: self._sterge_favorit(nume)).grid(row=0, column=2, padx=(0, 6))

        for w in (item, pereche, categorie):
            w.bind("<Button-1>", lambda e: self.aplica_favorit(fav))
            w.bind("<Enter>", lambda e: item.configure(border_color=ACCENT))
            w.bind("<Leave>", lambda e: item.configure(border_color=BORDER))
        return item

    def _reconstruieste_favorite(self):
        for w in self.lista_favorite.winfo_children():
            w.destroy()
        favorite = self._citeste_favorite()
        if not favorite:
            ctk.CTkLabel(self.lista_favorite, text="Apasă ☆ Favorit ca să salvezi perechea\nde unități "
                                                   "pe care o folosești des.",
                         font=self.f_mic, text_color=MUTED, justify="left", anchor="w") \
                .grid(row=0, column=0, sticky="w", padx=6)
        for i, (nume, fav) in enumerate(favorite.items()):
            self._element_favorit(nume, fav).grid(row=i, column=0, sticky="ew", padx=4, pady=3)
        # inaltimea listei se potriveste in _inaltime_favorite, cand tkinter a asezat randurile noi
        self._actualizeaza_btn_favorit()

    def _inaltime_favorite(self):
        """Inaltimea listei = cat continutul, dar cel mult INALTIME_MAX_FAVORITE (apoi se deruleaza)."""
        continut = self.lista_favorite.winfo_reqheight() / ctk.ScalingTracker.get_widget_scaling(self)
        inaltime = round(min(continut, INALTIME_MAX_FAVORITE))
        if self.lista_favorite.cget("height") != inaltime:
            self.lista_favorite.configure(height=inaltime)

    def _actualizeaza_btn_favorit(self):
        if not hasattr(self, "btn_favorit"):
            return
        # acelasi buton secundar; cand perechea e in favorite primeste doar culoarea de accent
        if self._favorit_curent() is not None:
            self.btn_favorit.configure(text="★  Favorit", text_color=ACCENT, fg_color=ACCENT_SOFT,
                                       hover_color=ACCENT_SOFT)
        else:
            self.btn_favorit.configure(text="☆  Favorit", text_color=TEXT, fg_color=FIELD, hover_color=FIELD_HOVER)

    def _la_redimensionare(self, event):
        if event.widget is not self:  # evenimentul vine si de la fiecare widget din fereastra
            return
        if self._fereastra_ingusta() != self._ingusta:  # a trecut pragul: ascundem / aratam panoul
            self._aplica_panou()

    def sterge_istoric(self):
        if not self.istoric.intrari:
            return
        if messagebox.askyesno("Șterge istoricul", f"Sigur ștergi toate cele {len(self.istoric)} conversii "
                                                   "din istoric?\nAcțiunea nu poate fi anulată.", parent=self):
            self.istoric.sterge_tot()
            self._reconstruieste_istoric()
            self.arata_stare("Istoricul a fost șters.", SUCCESS)

    def salveaza_in_istoric(self):
        if self.ultima_conversie is None:
            self.arata_stare("Introdu mai întâi o valoare validă.", ERROR)
            return
        valoare, din_u, in_u, rez = self.ultima_conversie
        if self.istoric.adauga(self.categorie, valoare, din_u, in_u, rez) is None:
            self.arata_stare("Conversia este deja salvată.", MUTED)
            return
        self._reconstruieste_istoric()
        self._arata_sectiunea("istoric")  # in fereastra ingusta ramane ascuns (ar acoperi campul valorii)
        self.arata_stare("✓  Salvat în istoric", SUCCESS)

    def restaureaza(self, intrare):
        if intrare["categorie"] not in CATEGORII:
            return
        self.selecteaza_categoria(intrare["categorie"])
        self.menu_din.set(self._eticheta(intrare["din"]))
        self.menu_in.set(self._eticheta(intrare["in"]))
        self.var_valoare.set(str(intrare["valoare"]))  # valoarea exacta, nu cea scurtata pentru afisare
        self.entry_valoare.focus_set()
        self.entry_valoare.icursor("end")

    # ============================================================ logica
    def _eticheta(self, cod):
        nume, simbol = CATEGORII[self.categorie]["unitati"].get(cod, (cod, cod))
        return simbol if nume == simbol else f"{nume} ({simbol})"

    def _cod(self, eticheta):
        for cod in CATEGORII[self.categorie]["convertor"].unitati_valide:
            if self._eticheta(cod) == eticheta:
                return cod
        return eticheta

    def _simbol(self, cod):
        return CATEGORII[self.categorie]["unitati"].get(cod, (cod, cod))[1]

    def selecteaza_categoria(self, nume):
        if nume == self.categorie:
            return
        self.categorie = nume
        cat = CATEGORII[nume]
        self._actualizeaza_nav()
        self.lbl_titlu.configure(text=nume)
        self.lbl_descriere.configure(text=cat["descriere"])

        if cat["convertor"] is None:
            self.view_convertor.grid_remove()
            self.lbl_lucru_badge.configure(text=cat["badge"])
            self.lbl_lucru_text.configure(text=cat.get("in_lucru", ""))
            self.view_in_lucru.grid(row=0, column=0, sticky="new", padx=(0, 10))
            self.pagina._parent_canvas.yview_moveto(0)  # categoria noua se vede de sus
            self.ultima_conversie = None
            return

        self.view_in_lucru.grid_remove()
        self.view_convertor.grid(row=0, column=0, sticky="new", padx=(0, 10))
        self.pagina._parent_canvas.yview_moveto(0)  # categoria noua se vede de sus

        if isinstance(cat["convertor"], ValutaConvert):
            self.bara_curs.grid(row=0, column=0, sticky="ew", pady=(0, 12))
            self._actualizeaza_info_curs()
        else:
            self.bara_curs.grid_remove()
        self.lbl_toate.configure(text="VALUTE POPULARE" if "grila" in cat else "ÎN TOATE UNITĂȚILE")

        self._incarca_unitati()
        self.entry_valoare.focus_set()

    def _incarca_unitati(self, pastreaza=None):
        """Umple meniurile si grila cu unitatile categoriei curente.

        pastreaza = (din, in): perechea de coduri de pastrat (ex. dupa actualizarea cursului).
        """
        cat = CATEGORII[self.categorie]
        valide = cat["convertor"].unitati_valide
        primele = [c for c in cat.get("primele", []) if c in valide]
        coduri = primele + [c for c in valide if c not in primele]
        etichete = [self._eticheta(c) for c in coduri]
        self.menu_din.configure(values=etichete)
        self.menu_in.configure(values=etichete)
        # perechea implicita din CATEGORII; daca lipseste (sau nu mai exista in convert.py),
        # luam primele doua unitati din lista
        din_u, in_u = pastreaza or cat.get("implicit", (None, None))
        self.menu_din.set(self._eticheta(din_u) if din_u in coduri else etichete[0])
        self.menu_in.set(self._eticheta(in_u) if in_u in coduri else etichete[min(1, len(etichete) - 1)])

        for w in self.grila_unitati.winfo_children():
            w.destroy()
        self.celule_unitati = {}
        grila = [c for c in cat.get("grila", coduri) if c in valide]
        for i, cod in enumerate(grila):
            self.celule_unitati[cod] = self._celula_unitate(cod, i)

        self.recalculeaza()

    # ============================================================ curs valutar
    def _actualizeaza_info_curs(self):
        convertor = CATEGORII["Curs valutar"]["convertor"]
        info = convertor.info_curs()
        if self._curs_in_actualizare:
            text, culoare = "Se descarcă cursul la zi…", MUTED
        elif info["este_live"]:
            text, culoare = "Curs la zi", SUCCESS
        elif info["sursa"] == "Fallback offline":
            text, culoare = "Offline – valori orientative", ERROR
        else:
            text, culoare = "Offline – ultimul curs salvat", ACCENT
        sursa = str(info["sursa"])
        if sursa.startswith("Cache local (") and sursa.endswith(")"):
            sursa = sursa[len("Cache local ("):-1]
        self.lbl_curs_punct.configure(text_color=culoare)
        self.lbl_curs_info.configure(text=f"{text}  ·  {info['numar_valute']} valute\n"
                                          f"{sursa}  ·  {data_scurta(info['data_curs'])}")
        self.btn_actualizeaza.configure(state="disabled" if self._curs_in_actualizare else "normal",
                                        text="Se actualizează…" if self._curs_in_actualizare
                                        else "↻  Actualizează cursul")

    def actualizeaza_cursul(self):
        """Descarca cursul la zi intr-un fir separat, ca fereastra sa nu se blocheze."""
        if self._curs_in_actualizare:
            return
        self._curs_in_actualizare = True
        self._curs_nou = None
        if self.categorie == "Curs valutar":
            self._actualizeaza_info_curs()

        def descarca():
            # obiect nou, ca GUI-ul sa poata folosi in continuare cursul vechi in timpul descarcarii
            self._curs_nou = ValutaConvert(actualizeaza_automat=True)

        threading.Thread(target=descarca, daemon=True).start()
        self.after(200, self._verifica_curs_nou)

    def _verifica_curs_nou(self):
        # tkinter nu poate fi folosit din alt fir, asa ca verificam periodic din firul principal
        if self._curs_nou is None:
            self.after(200, self._verifica_curs_nou)
            return
        nou, self._curs_nou = self._curs_nou, None
        self._curs_in_actualizare = False
        CATEGORII["Curs valutar"]["convertor"] = nou
        if self.categorie == "Curs valutar":
            pereche = (self._cod(self.menu_din.get()), self._cod(self.menu_in.get()))
            self._actualizeaza_info_curs()
            self._incarca_unitati(pastreaza=pereche)
            if nou.este_live:
                self.arata_stare("✓  Curs actualizat", SUCCESS)
            else:
                self.arata_stare("Nu s-a putut descărca cursul (fără internet?). Se folosește cursul salvat.",
                                 ERROR)

    def _celula_unitate(self, cod, index):
        coloana = index % 4
        celula = ctk.CTkFrame(self.grila_unitati, fg_color=CARD, corner_radius=10, border_width=1,
                              border_color=BORDER)
        celula.grid(row=index // 4, column=coloana, sticky="ew", padx=(0 if coloana == 0 else 8, 0), pady=4)
        celula.grid_columnconfigure(0, weight=1)
        nume = ctk.CTkLabel(celula, text=CATEGORII[self.categorie]["unitati"].get(cod, (cod,))[0],
                            font=self.f_mic, text_color=MUTED, anchor="w", height=18, cursor="hand2")
        nume.grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 0))
        valoare = ctk.CTkLabel(celula, text="—", font=self.f_grila, text_color=TEXT, anchor="w", height=22,
                               cursor="hand2")
        valoare.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))

        def alege(_e=None):
            self.menu_in.set(self._eticheta(cod))
            self.recalculeaza()

        for w in (celula, nume, valoare):
            w.bind("<Button-1>", alege)
            w.bind("<Enter>", lambda e: celula.configure(border_color=ACCENT))
            w.bind("<Leave>", lambda e: celula.configure(border_color=BORDER))
        return celula, valoare

    def recalculeaza(self):
        cat = CATEGORII.get(self.categorie)
        if not cat or cat["convertor"] is None:
            return
        convertor = cat["convertor"]
        text = normalizeaza(self.var_valoare.get())
        din_u = self._cod(self.menu_din.get())
        in_u = self._cod(self.menu_in.get())
        self.ultima_conversie = None
        self._actualizeaza_btn_favorit()  # ★ daca perechea curenta e deja in favorite

        for cod, (celula, lbl) in self.celule_unitati.items():
            selectat = cod == in_u
            culoare = ACCENT_SOFT if selectat else CARD
            if celula.cget("fg_color") != culoare:  # evitam redesenarea inutila (palpaire)
                celula.configure(fg_color=culoare)
            lbl.configure(text="—", text_color=ACCENT if selectat else TEXT)

        if not text:
            self.lbl_rezultat.configure(text="—")
            self._potriveste_fonturi()
            self.arata_stare("Introdu o valoare de convertit.", MUTED, permanent=True)
            return

        try:
            rezultat = convertor.converteste(text, din_u, in_u)
            if not math.isfinite(float(text)):
                raise ValueError("Introdu un număr finit.")
        except ValueError as e:
            self.lbl_rezultat.configure(text="—")
            self._potriveste_fonturi()
            self.arata_stare(str(e), ERROR, permanent=True)
            self.entry_valoare.configure(border_color=ERROR)
            return

        self.entry_valoare.configure(border_color=ACCENT if self.focus_get() is not None else FIELD)
        # doar numarul: unitatea se vede in meniul de alaturi
        self.lbl_rezultat.configure(text=formateaza(rezultat, cat.get("zecimale_fixe")))
        self.ultima_conversie = (text, din_u, in_u, rezultat)

        if rezultat == 0 and float(text) != 0:
            self.arata_stare(f"Rezultatul este prea mic pentru precizia de calcul "
                             f"({cat.get('zecimale', 3)} zecimale).", MUTED, permanent=True)
        elif isinstance(convertor, ValutaConvert):
            curs = convertor.obtine_curs(din_u, in_u)
            self.arata_stare(f"1 {din_u} = {formateaza(curs)} {in_u}   ·   "
                             "Apasă Enter pentru a salva conversia în istoric.", MUTED, permanent=True)
        else:
            self.arata_stare("Apasă Enter pentru a salva conversia în istoric.", MUTED, permanent=True)

        for cod, (_, lbl) in self.celule_unitati.items():
            try:
                lbl.configure(text=f"{formateaza(convertor.converteste(text, din_u, cod), cat.get('zecimale_fixe'))}"
                                   f" {self._simbol(cod)}")
            except ValueError:
                pass
        self._potriveste_fonturi()

    @staticmethod
    def _marime_care_incape(font, texte, latime_px, maxim, minim, scalare):
        """Cea mai mare marime de font (intre minim si maxim) la care toate textele incap."""
        proba = tkfont.Font(family=font.cget("family"), weight=font.cget("weight"))
        for marime in range(maxim, minim - 1, -1):
            proba.configure(size=-round(marime * scalare))
            if all(proba.measure(t) <= latime_px for t in texte):
                return marime
        return minim

    def _potriveste_fonturi(self):
        """Micsoreaza rezultatul si valorile din grila daca numerele nu incap in casute."""
        if not hasattr(self, "lbl_rezultat"):
            return
        scalare = ctk.ScalingTracker.get_widget_scaling(self)
        latime = self.cutie_rezultat.winfo_width() - round(28 * scalare)  # minus padx=14 stanga+dreapta
        if latime > 1:
            marime = self._marime_care_incape(self.f_rezultat, [self.lbl_rezultat.cget("text")], latime,
                                              30, 14, scalare)
            if self.f_rezultat.cget("size") != marime:
                self.f_rezultat.configure(size=marime)
        celule = list(self.celule_unitati.values())
        if celule:
            # latimea unei celule din latimea grilei (celulele noi nu au inca latimea lor reala):
            # 4 coloane egale, 8 px intre ele, minus padx=12 stanga+dreapta in celula
            latime = (self.grila_unitati.winfo_width() - round(3 * 8 * scalare)) / 4 - round(24 * scalare)
            if latime > 1:
                marime = self._marime_care_incape(self.f_grila, [lbl.cget("text") for _, lbl in celule],
                                                  latime, 14, 9, scalare)
                if self.f_grila.cget("size") != marime:
                    self.f_grila.configure(size=marime)

    def inverseaza(self):
        if CATEGORII[self.categorie]["convertor"] is None:
            return
        din_e, in_e = self.menu_din.get(), self.menu_in.get()
        self.menu_din.set(in_e)
        self.menu_in.set(din_e)
        self.recalculeaza()

    def copiaza_rezultat(self):
        if self.ultima_conversie is None:
            self.arata_stare("Nu există niciun rezultat de copiat.", ERROR)
            return
        self.clipboard_clear()
        self.clipboard_append(formateaza(self.ultima_conversie[3], CATEGORII[self.categorie].get("zecimale_fixe")))
        self.arata_stare("✓  Rezultat copiat în clipboard", SUCCESS)

    def arata_stare(self, text, culoare=MUTED, permanent=False):
        """Afiseaza un mesaj sub rezultat; mesajele temporare dispar dupa 2.5 s."""
        if self._status_job:
            self.after_cancel(self._status_job)
            self._status_job = None
        if not hasattr(self, "lbl_stare"):
            return
        self.lbl_stare.configure(text=text, text_color=culoare)
        if not permanent:
            self._status_job = self.after(2500, self._revino_la_stare)

    def _revino_la_stare(self):
        self._status_job = None
        self.recalculeaza()


if __name__ == "__main__":
    app = ConverterGUI()
    app.mainloop()
