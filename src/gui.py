"""Interfata grafica a convertorului de unitati (customtkinter).

Logica de conversie este in convert.py (si canversie_valutara.py pentru valute),
iar istoricul in istoric.py.
Pentru a adauga o categorie noua (ex. Volum), se completeaza intrarea ei din
CATEGORII cu un obiect convertor care are `unitati_valide` si `converteste()`.
"""
import math
import threading
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from canversie_valutara import ValutaConvert
from convert import (LungimeConvert, MasaConvert, TemperaturaConvert, TimpConvert, VitezaConvert,
                     VolumConvert)
from istoric import Istoric

DIR = Path(__file__).parent

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme(str(DIR / "gui_theme.json"))

# ---------------------------------------------------------------- culori
# fiecare culoare este (mod luminos, mod intunecat)
BG = ("#f3f4f8", "#0e1016")
SIDEBAR = ("#ffffff", "#141720")
CARD = ("#ffffff", "#1a1e28")
FIELD = ("#f1f3f8", "#232837")
FIELD_HOVER = ("#e6e9f2", "#2b3142")
BORDER = ("#e3e6ee", "#2a3040")
ACCENT = ("#4f6bed", "#7c93ff")
ACCENT_HOVER = ("#3f59d6", "#93a6ff")
ACCENT_SOFT = ("#e8ecff", "#232a47")
ON_ACCENT = ("#ffffff", "#0b0e18")
TEXT = ("#161a23", "#e7e9f0")
MUTED = ("#6b7280", "#8a92a6")
ERROR = ("#d64545", "#ff7b7b")
SUCCESS = ("#1f9d55", "#4ade80")

# ---------------------------------------------------------------- categorii
# unitati: cod (cum il asteapta convert.py) -> (nume afisat, simbol)
MAX_CARACTERE = 12  # lungimea maxima a valorii introduse

# implicit: perechea de unitati selectata cand deschizi categoria (din -> in)
# Ordinea unitatilor din meniuri e cea din `unitati_valide` din convert.py.
# Optional: "primele" = unitatile puse primele in meniu, "grila" = unitatile afisate in
# grila "In toate unitatile" (la valute ar fi altfel ~160 de casute), "zecimale" =
# precizia cu care rotunjeste convertorul (implicit 3).

# Numele valutelor populare; restul valutelor (din API) apar doar cu codul lor (ex. "AED").
NUME_VALUTE = {
    "RON": ("Leu românesc", "RON"), "EUR": ("Euro", "EUR"), "USD": ("Dolar american", "USD"),
    "GBP": ("Liră sterlină", "GBP"), "CHF": ("Franc elvețian", "CHF"), "MDL": ("Leu moldovenesc", "MDL"),
    "BGN": ("Leva bulgărească", "BGN"), "HUF": ("Forint maghiar", "HUF"), "PLN": ("Zlot polonez", "PLN"),
    "CAD": ("Dolar canadian", "CAD"), "AUD": ("Dolar australian", "AUD"), "JPY": ("Yen japonez", "JPY"),
}
CATEGORII = {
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


def formateaza(numar):
    """1.500 -> '1.5', 2500.0 -> '2500', fara notatie stiintifica."""
    if numar is None:
        return "—"
    if abs(numar) >= 1e9:  # numere foarte mari: notatie scurta (1.235e+11), ca sa incapa in casute
        return f"{numar:.4g}"
    text = f"{numar:.6f}".rstrip("0").rstrip(".")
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

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._construieste_sidebar()
        self._construieste_continut()
        self._construieste_istoric()

        self.bind("<Return>", lambda e: self.salveaza_in_istoric())
        self.bind("<KP_Enter>", lambda e: self.salveaza_in_istoric())
        self.bind("<Escape>", lambda e: self.var_valoare.set(""))

        self.selecteaza_categoria("Temperatură")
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
        self.btn_istoric = ctk.CTkButton(antet, text="Ascunde istoricul", width=150, height=36,
                                         fg_color=CARD, hover_color=FIELD_HOVER, text_color=TEXT,
                                         border_width=1, border_color=BORDER,
                                         font=self.f_normal, command=self.comuta_istoric)
        self.btn_istoric.grid(row=0, column=1, rowspan=2, sticky="e")

        # pagina se poate derula (scroll) daca fereastra e prea mica pentru continut
        self.pagina = ctk.CTkScrollableFrame(zona, fg_color="transparent", corner_radius=0,
                                             scrollbar_button_color=BORDER,
                                             scrollbar_button_hover_color=MUTED)
        self.pagina.grid(row=1, column=0, sticky="nsew")
        self.pagina.grid_columnconfigure(0, weight=1)

        self.view_convertor = self._construieste_convertor(self.pagina)
        self.view_in_lucru = self._construieste_in_lucru(self.pagina)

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
        self.lbl_rezultat = ctk.CTkLabel(cutie, text="—", font=self.f_mare, text_color=ACCENT, anchor="w")
        self.lbl_rezultat.grid(row=0, column=0, sticky="ew", padx=14)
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
        ctk.CTkButton(actiuni, text="Copiază rezultatul", height=40, corner_radius=10, fg_color=FIELD,
                      hover_color=FIELD_HOVER, text_color=TEXT, font=self.f_normal,
                      command=self.copiaza_rezultat).pack(side="left", padx=10)
        # Locul pentru extensia "Favorite" (Nechitescu Alexandru / Holbea Gabriela):
        # se leaga command=... la functia care salveaza perechea de unitati curenta.
        ctk.CTkButton(actiuni, text="☆  Favorite", height=40, corner_radius=10, fg_color="transparent",
                      border_width=1, border_color=BORDER, text_color=MUTED, hover_color=FIELD,
                      font=self.f_normal, state="disabled").pack(side="left")

        # --- toate unitatile
        self.lbl_toate = ctk.CTkLabel(view, text="ÎN TOATE UNITĂȚILE", font=self.f_eticheta, text_color=MUTED,
                                      anchor="w")
        self.lbl_toate.grid(row=2, column=0, sticky="w", pady=(22, 8))
        self.grila_unitati = ctk.CTkFrame(view, fg_color="transparent")
        self.grila_unitati.grid(row=3, column=0, sticky="ew")
        self.grila_unitati.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="col")
        self.celule_unitati = {}
        return view

    def _lungime_ok(self, text_nou):
        """Apelata de tkinter la fiecare tasta/lipire: refuza textul daca devine prea lung."""
        if len(text_nou) <= MAX_CARACTERE:
            return True
        self.bell()
        self.arata_stare(f"Valoarea poate avea maxim {MAX_CARACTERE} caractere.", ERROR)
        return False

    def _meniu_unitati(self, parinte):
        return ctk.CTkOptionMenu(parinte, values=["—"], width=220, height=60, corner_radius=12,
                                 fg_color=FIELD, button_color=FIELD, button_hover_color=FIELD_HOVER,
                                 text_color=TEXT, font=self.f_bold, dropdown_font=self.f_normal,
                                 dynamic_resizing=False, command=lambda _: self.recalculeaza())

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
        self.panou_istoric = ctk.CTkFrame(self, fg_color=SIDEBAR, corner_radius=0, width=310)
        self.panou_istoric.grid(row=0, column=2, sticky="nse")
        self.panou_istoric.grid_propagate(False)
        self.panou_istoric.grid_columnconfigure(0, weight=1)
        self.panou_istoric.grid_rowconfigure(1, weight=1)

        antet = ctk.CTkFrame(self.panou_istoric, fg_color="transparent")
        antet.grid(row=0, column=0, sticky="ew", padx=18, pady=(26, 10))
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
        self.lista_istoric.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 12))
        self.lista_istoric.grid_columnconfigure(0, weight=1)

        self.lbl_istoric_gol = ctk.CTkLabel(self.lista_istoric, text="Nicio conversie salvată încă.\n\n"
                                            "Apasă Enter după o conversie\npentru a o salva aici.",
                                            font=self.f_mic, text_color=MUTED, justify="center")
        self.istoric_vizibil = True
        self._reconstruieste_istoric()

    def _element_istoric(self, intrare):
        cat = CATEGORII.get(intrare["categorie"], {})
        unitati = cat.get("unitati", {})
        simbol = lambda cod: unitati.get(cod, (cod, cod))[1]

        item = ctk.CTkFrame(self.lista_istoric, fg_color=CARD, corner_radius=10, border_width=1,
                            border_color=BORDER)
        item.grid_columnconfigure(0, weight=1)
        sus = f"{formateaza(float(intrare['valoare']))} {simbol(intrare['din'])}  →  " \
              f"{formateaza(intrare['rezultat'])} {simbol(intrare['in'])}"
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

    def comuta_istoric(self):
        if self.istoric_vizibil:
            self.panou_istoric.grid_remove()
            self.btn_istoric.configure(text="Arată istoricul")
        else:
            self.panou_istoric.grid()
            self.btn_istoric.configure(text="Ascunde istoricul")
        self.istoric_vizibil = not self.istoric_vizibil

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
        if not self.istoric_vizibil:
            self.comuta_istoric()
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
        valoare = ctk.CTkLabel(celula, text="—", font=self.f_bold, text_color=TEXT, anchor="w", height=22,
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

        for cod, (celula, lbl) in self.celule_unitati.items():
            selectat = cod == in_u
            culoare = ACCENT_SOFT if selectat else CARD
            if celula.cget("fg_color") != culoare:  # evitam redesenarea inutila (palpaire)
                celula.configure(fg_color=culoare)
            lbl.configure(text="—", text_color=ACCENT if selectat else TEXT)

        if not text:
            self.lbl_rezultat.configure(text="—")
            self.arata_stare("Introdu o valoare de convertit.", MUTED, permanent=True)
            return

        try:
            rezultat = convertor.converteste(text, din_u, in_u)
            if not math.isfinite(float(text)):
                raise ValueError("Introdu un număr finit.")
        except ValueError as e:
            self.lbl_rezultat.configure(text="—")
            self.arata_stare(str(e), ERROR, permanent=True)
            self.entry_valoare.configure(border_color=ERROR)
            return

        self.entry_valoare.configure(border_color=ACCENT if self.focus_get() is not None else FIELD)
        self.lbl_rezultat.configure(text=f"{formateaza(rezultat)} {self._simbol(in_u)}")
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
                lbl.configure(text=f"{formateaza(convertor.converteste(text, din_u, cod))} {self._simbol(cod)}")
            except ValueError:
                pass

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
        self.clipboard_append(formateaza(self.ultima_conversie[3]))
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
