"""TEST: porneste aplicatia cu o paleta de culori alternativa, ca s-o compari cu tema
din gui.py (Cozy).

    python test_teme.py              (Monocrom)
    python test_teme.py Monocrom

Nu modifica gui.py si nu salveaza nimic: culorile se schimba doar in procesul
pornit din acest fisier. Aplicatia normala (gui.py) ramane neschimbata.
Daca nu mai ai nevoie de ea, sterge pur si simplu acest fisier.

Fiecare culoare e (mod luminos, mod intunecat). Paleta are contrast de cel
putin 4.5:1 pentru text, in ambele moduri.
"""
import sys

import gui

TEME = {
    # alb, negru si gri; accentul e negru (in modul intunecat, alb); rosu si verde sobre
    "Monocrom": dict(
        BG=("#f7f7f7", "#0a0a0a"), SIDEBAR=("#ffffff", "#111111"), CARD=("#ffffff", "#161616"),
        FIELD=("#f0f0f0", "#1f1f1f"), FIELD_HOVER=("#e5e5e5", "#292929"), BORDER=("#e2e2e2", "#2a2a2a"),
        ACCENT=("#171717", "#f5f5f5"), ACCENT_HOVER=("#333333", "#d4d4d4"), ACCENT_SOFT=("#ebebeb", "#262626"),
        ON_ACCENT=("#ffffff", "#0a0a0a"), TEXT=("#171717", "#ededed"), MUTED=("#5c5c5c", "#a3a3a3"),
        ERROR=("#b42318", "#f97066"), SUCCESS=("#067647", "#47cd89"),
        SINA_COMUTATOR=("#5c5c5c", "#a3a3a3"),
    ),
}


def aplica_tema(nume):
    """Inlocuieste culorile din gui.py doar in memorie, inainte sa se construiasca fereastra.
    Bara de derulare si comutatorul se potrivesc singure (gui.potriveste_tema_ctk)."""
    for cheie, culoare in TEME[nume].items():
        setattr(gui, cheie, culoare)
    # arata_stare(..., culoare=MUTED) si-a luat culoarea implicita cand s-a citit gui.py
    gui.ConverterGUI.arata_stare.__defaults__ = (gui.MUTED, False)


if __name__ == "__main__":
    nume = sys.argv[1] if len(sys.argv) > 1 else "Monocrom"
    if nume not in TEME:
        sys.exit(f"Tema necunoscuta: {nume}. Alege din: {', '.join(TEME)}")
    aplica_tema(nume)
    app = gui.ConverterGUI()
    app.title(f"Convertor de unități — TEST temă {nume}")
    app.mainloop()
