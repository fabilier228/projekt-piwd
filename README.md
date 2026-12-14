# Bustabit – przygotowanie i walidacja danych

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/main.py     # pipeline -> data/processed/*.csv, report/img, report/tables, report/report.html
```

| plik | rola |
|---|---|
| `data/bustabit.csv` | dane źródłowe (Kaggle) – tylko do odczytu |
| `data/external/btc_usd_daily.csv` | kurs BTC-USD z Yahoo Finance (cache; usuń, aby pobrać ponownie) |
| `src/data.py` | wczytanie, kurs BTC, tabela kontrolna, reguły poprawności, czyszczenie, łączenie |
| `src/features.py` | nowe zmienne: tabele `bets`, `players`, `games`, `time` |
| `src/analysis.py` | obserwacje nietypowe, braki/imputacja, rankingi, selekcja, słownik zmiennych |
| `src/main.py` | uruchamia całość i zapisuje wyniki |
| `src/figures.py`, `src/tables.py` | wykresy (`report/img/`) i tabele (`report/tables/`, `key_numbers.json`) do raportu |
| `report/report.md` | tekst raportu (PL); `src/build_report.py` składa z niego samodzielny `report/report.html` |
| `data/processed/` | `bets`, `players`, `games`, `time`, zbiory `sel_*` pod pytania, `selection.csv`, `dictionary.csv` |
