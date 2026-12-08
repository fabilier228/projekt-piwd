# Bustabit – przygotowanie i walidacja danych

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/main.py                                        # pipeline -> data/processed/*.csv
.venv/bin/jupyter nbconvert --to html --execute report.ipynb        # raport -> report.html
```

| plik | rola |
|---|---|
| `data/bustabit.csv` | dane źródłowe (Kaggle) – tylko do odczytu |
| `data/external/btc_usd_daily.csv` | kurs BTC-USD z Yahoo Finance (cache; usuń, aby pobrać ponownie) |
| `src/data.py` | wczytanie, kurs BTC, tabela kontrolna, reguły poprawności, czyszczenie, łączenie |
| `src/features.py` | nowe zmienne: tabele `bets`, `players`, `games`, `time` |
| `src/analysis.py` | obserwacje nietypowe, braki/imputacja, rankingi, selekcja, słownik zmiennych |
| `src/main.py` | uruchamia całość i zapisuje wyniki |
| `report.ipynb` / `report.html` | raport (PL) z kodem, tabelami i wykresami |
| `data/processed/` | `bets`, `players`, `games`, `time`, zbiory `sel_*` pod pytania, `selection.csv`, `dictionary.csv` |
