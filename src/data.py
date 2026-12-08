"""Pozyskanie, kontrola jakosci i czyszczenie danych Bustabit + kurs BTC/USD."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = ROOT / "data" / "bustabit.csv"
BTC_CSV = ROOT / "data" / "external" / "btc_usd_daily.csv"

BITS_PER_BTC = 1_000_000          # 1 bit = 1/1 000 000 BTC
PROFIT_TOLERANCE = 0.01           # dopuszczalna roznica wzgledna (zaokraglenia CashedOut/Bonus)

# poziomy pomiaru kolumn zrodlowych (do tabeli kontrolnej)
MEASUREMENT = {
    "Id": "nominalny (identyfikator)", "GameID": "nominalny (identyfikator)",
    "Username": "nominalny", "Bet": "stosunkowy", "CashedOut": "stosunkowy",
    "Bonus": "stosunkowy", "Profit": "przedzialowy", "BustedAt": "stosunkowy",
    "PlayDate": "przedzialowy (czas)",
}


# --------------------------------------------------------------------------- pozyskanie
def load_raw(path=RAW_CSV):
    """Wczytuje oryginalny CSV bez zadnych modyfikacji (plik zrodlowy pozostaje nietkniety)."""
    return pd.read_csv(
        path,
        dtype={"Id": "int64", "GameID": "int64", "Username": "string", "Bet": "float64",
               "CashedOut": "float64", "Bonus": "float64", "Profit": "float64",
               "BustedAt": "float64", "PlayDate": "string"},
        na_values=["NA"], keep_default_na=False,
    )


def load_btc_price(start, end, path=BTC_CSV, refresh=False):
    """Dzienny kurs BTC-USD (Yahoo Finance przez yfinance), zapisywany w cache CSV.

    Kolejne uruchomienia czytaja plik lokalny - skrypt dziala bez dostepu do sieci.
    """
    if path.exists() and not refresh:
        return pd.read_csv(path, parse_dates=["date"]).assign(date=lambda d: d["date"].dt.date)

    import yfinance as yf
    raw = yf.download("BTC-USD", start=str(start), end=str(end), interval="1d",
                      progress=False, auto_adjust=False)
    raw.columns = raw.columns.get_level_values(0)  # splaszczenie MultiIndex (Price, Ticker)
    btc = (raw.reset_index()
              .rename(columns={"Date": "date", "Open": "btc_open", "High": "btc_high",
                               "Low": "btc_low", "Close": "btc_usd"})
              [["date", "btc_open", "btc_high", "btc_low", "btc_usd"]])
    btc["date"] = pd.to_datetime(btc["date"]).dt.date
    path.parent.mkdir(parents=True, exist_ok=True)
    btc.to_csv(path, index=False)
    return btc


# --------------------------------------------------------------------------- jakosc
def control_table(df):
    """Tabela kontrolna: typ, poziom pomiaru, unikaty, braki, min, max."""
    rows = []
    for col in df.columns:
        s = df[col]
        numeric = pd.api.types.is_numeric_dtype(s)
        rows.append({
            "zmienna": col,
            "typ": str(s.dtype),
            "poziom pomiaru": MEASUREMENT.get(col, ""),
            "unikalne": s.nunique(dropna=True),
            "braki": int(s.isna().sum()),
            "% brakow": round(100 * s.isna().mean(), 3),
            "min": s.min() if numeric or col == "PlayDate" else "n/d",
            "max": s.max() if numeric or col == "PlayDate" else "n/d",
        })
    return pd.DataFrame(rows)


def profit_formula(df):
    """Profit wg dokumentacji: Bet*CashedOut + Bet*Bonus% - Bet."""
    return df["Bet"] * df["CashedOut"] + df["Bet"] * df["Bonus"] / 100 - df["Bet"]


def validation_checks(df):
    """Reguly poprawnosci - zwraca liczbe rekordow naruszajacych kazda regule."""
    win = df["CashedOut"].notna()
    diff = (df["Profit"] - profit_formula(df)).abs()
    tol = np.maximum(0.02, PROFIT_TOLERANCE * df["Bet"])
    per_game = df.groupby("GameID")["BustedAt"].nunique()
    checks = {
        "duplikaty Id": df["Id"].duplicated().sum(),
        "duplikaty pary (Username, GameID)": df.duplicated(["Username", "GameID"]).sum(),
        "pelne duplikaty wierszy (bez Id)": df.drop(columns="Id").duplicated().sum(),
        "Bet <= 0": (df["Bet"] <= 0).sum(),
        "Bet niecalkowity": (df["Bet"] % 1 != 0).sum(),
        "BustedAt == 0 (niemozliwy mnoznik)": (df["BustedAt"] == 0).sum(),
        "0 < BustedAt < 1": ((df["BustedAt"] > 0) & (df["BustedAt"] < 1)).sum(),
        "CashedOut < 1": (df["CashedOut"] < 1).sum(),
        "CashedOut > BustedAt": (df["CashedOut"] > df["BustedAt"]).sum(),
        "wygrana przy BustedAt <= 1": (win & (df["BustedAt"] <= 1)).sum(),
        "Bonus < 0": (df["Bonus"] < 0).sum(),
        "Profit < 0 przy wygranej": (win & (df["Profit"] < 0)).sum(),
        "Profit != wzor (poza tolerancja zaokraglen)": (win & (diff > tol)).sum(),
        "Profit != wzor (dowolna roznica > 0.02)": (win & (diff > 0.02)).sum(),
        "niespojny wzorzec brakow CashedOut/Bonus/Profit":
            (df[["CashedOut", "Bonus", "Profit"]].isna().nunique(axis=1) > 1).sum(),
        "gry z roznym BustedAt w obrebie GameID": (per_game > 1).sum(),
        "Username pusty": (df["Username"].str.strip() == "").sum(),
        "Username z bialymi znakami na brzegach": (df["Username"] != df["Username"].str.strip()).sum(),
    }
    return pd.DataFrame({"regula": checks.keys(), "liczba naruszen": [int(v) for v in checks.values()]})


# --------------------------------------------------------------------------- czyszczenie
def clean(raw, btc):
    """Czyszczenie + laczenie z kursem BTC. Oryginalne kolumny zostaja, zmiany sa flagowane."""
    df = raw.copy()
    df["play_dt"] = pd.to_datetime(df["PlayDate"], utc=True)
    df["date"] = df["play_dt"].dt.date

    # BustedAt == 0 to kod "instabust" (ok. 1 na 100 gier kasyno wygrywa natychmiast).
    # Nie jest to brak danych - zapisujemy flage i rekodujemy na mnoznik 1.00x.
    # (BustedAt == 1.00 to zwykly crash przy 1.00x - wyplata przy 1.00x daje sam bonus, to poprawne.)
    df["BustedAt_raw"] = df["BustedAt"]
    df["is_instabust"] = df["BustedAt_raw"] == 0
    df.loc[df["is_instabust"], "BustedAt"] = 1.0

    # wynik zakladu
    df["is_win"] = df["CashedOut"].notna()

    # Bonus: przy przegranej premia nie przysluguje -> 0 (imputacja dedukcyjna)
    df["bonus_imputed"] = df["Bonus"].isna()
    df["Bonus"] = df["Bonus"].fillna(0.0)

    # wynik netto: Profit dla wygranych, -Bet dla przegranych (imputacja dedukcyjna)
    df["net_profit_imputed"] = df["Profit"].isna()
    df["net_profit_bits"] = df["Profit"].where(df["is_win"], -df["Bet"])
    df["profit_formula_diff"] = (df["Profit"] - profit_formula(df)).round(4)

    # laczenie z kursem BTC (relacja N:1 po dacie UTC)
    n_before = len(df)
    df = df.merge(btc[["date", "btc_usd"]], on="date", how="left", validate="many_to_one")
    assert len(df) == n_before, "merge zmienil liczbe rekordow"
    assert df["btc_usd"].notna().all(), "brak kursu BTC dla czesci dat"

    # przeliczenia walutowe
    df["bet_btc"] = df["Bet"] / BITS_PER_BTC
    df["bet_usd"] = df["bet_btc"] * df["btc_usd"]
    df["net_profit_usd"] = df["net_profit_bits"] / BITS_PER_BTC * df["btc_usd"]

    # kontrola: dla wygranych wynik netto = Profit
    assert (df.loc[df["is_win"], "net_profit_bits"] == df.loc[df["is_win"], "Profit"]).all()
    return df.sort_values(["Username", "play_dt", "GameID"]).reset_index(drop=True)
