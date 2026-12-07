import csv

try:
    from .canversie_valutara import ValutaConvert
except ImportError:
    from canversie_valutara import ValutaConvert

try:
    from .convert import (
        LungimeConvert, MasaConvert, TemperaturaConvert,
        VolumConvert, TimpConvert, VitezaConvert
    )
except ImportError:
    from convert import (
        LungimeConvert, MasaConvert, TemperaturaConvert,
        VolumConvert, TimpConvert, VitezaConvert
    )


def conversii_in_lot(lista_conversii):
    """
    primeste o lista de genul:
    [{"categorie": "lungime", "valoare": 10, "din": "m", "in": "cm"}]
    si returneaza lista cu rezultatele gata de afisat in gui
    """
    # ne folosim de clasele din convert.py si de clasa de valuta
    convert = {
        "lungime": LungimeConvert(),
        "masa": MasaConvert(),
        "temperatura": TemperaturaConvert(),
        "volum": VolumConvert(),
        "timp": TimpConvert(),
        "viteza": VitezaConvert(),
        "valuta": ValutaConvert(actualizeaza_automat=False),
    }

    rezultate = []

    for item in lista_conversii:
        categorie = str(item.get("categorie", "")).strip().lower()
        val_raw = item.get("valoare", 0)
        din = str(item.get("din", "")).strip()
        inn = str(item.get("in", "")).strip()

        if categorie not in convert:
            rezultate.append(f"Categoria '{categorie}' nu exista.")
            continue

        # transformam in float si inlocuim virgula cu punct in caz ca se introduce cu virgula
        try:
            val = float(val_raw.strip().replace(",", ".")) if isinstance(val_raw, str) else val_raw
        except ValueError:
            rezultate.append(f"[Eroare]: Valoarea '{val_raw}' nu este un numar valid.")
            continue

        convertor = convert[categorie]

        try:
            rez = convertor.converteste(val, din, inn)
            rezultate.append(f"{val} {din} = {rez} {inn}")
        except ValueError as eroare:
            rezultate.append(f"[Eroare la {val} {din}]: {eroare}")

    return rezultate


def conversii_din_csv(cale_fisier):
    """
    citeste un fisier csv cu coloanele categorie, valoare, din, in
    si trimite datele mai departe in conversii_in_lot
    """
    lista_conversii = []
    erori_citire = []

    try:
        # utf-8-sig ca sa nu apara caractere ciudate daca e salvat csv-ul din excel
        with open(cale_fisier, mode="r", encoding="utf-8-sig", newline="") as f:
            prima_linie = f.readline()
            if not prima_linie:
                return ["[Eroare]: Fisierul CSV este gol."]

            # verificam daca fisierul foloseste ; sau , ca separator (excel pune uneori ;)
            delimiter = ";" if ";" in prima_linie and "," not in prima_linie else ","
            f.seek(0)  # ne intoarcem la inceputul fisierului

            cititor = csv.DictReader(f, delimiter=delimiter)

            for nr_linie, rand in enumerate(cititor, start=2):
                # curatam spatiile in plus din capul de tabel si din valori
                rand_curat = {
                    k.strip().lower(): (v.strip() if v is not None else "")
                    for k, v in rand.items()
                    if k is not None
                }

                # sarim peste liniile goale
                if not any(rand_curat.values()):
                    continue

                val_text = rand_curat.get("valoare", "").replace(",", ".")
                try:
                    valoare_num = float(val_text)
                except ValueError:
                    erori_citire.append(
                        f"[Eroare linia {nr_linie}]: Valoare invalida '{rand_curat.get('valoare', '')}'"
                    )
                    continue

                lista_conversii.append({
                    "categorie": rand_curat.get("categorie", ""),
                    "valoare": valoare_num,
                    "din": rand_curat.get("din", ""),
                    "in": rand_curat.get("in", "")
                })
    except FileNotFoundError:
        return [f"[Eroare]: Fisierul '{cale_fisier}' nu a fost gasit."]
    except Exception as e:
        return [f"[Eroare la citirea CSV]: {e}"]

    return erori_citire + conversii_in_lot(lista_conversii)


if __name__ == "__main__":
    # test cu lista directa
    date_test = [
        {"categorie": "lungime", "valoare": 5, "din": "km", "in": "m"},
        {"categorie": "viteza", "valoare": 100, "din": "km/h", "in": "mph"}
    ]

    print("Rezultate Batch:")
    for r in conversii_in_lot(date_test):
        print(r)

    # test cu fisier csv
    # print("\nRezultate din CSV:")
    # for r in conversii_din_csv("test.csv"):
    #     print(r)