"""Obserwacje nietypowe, braki danych, rankingi, selekcja rekordow i slownik zmiennych."""
import numpy as np
import pandas as pd

RNG_SEED = 2016
MIN_BETS_FOR_PLAYER_ANALYSIS = 20   # minimalna liczba zakladow, by wskazniki gracza byly stabilne


# --------------------------------------------------------------------------- obserwacje nietypowe
def tukey_bounds(x, k=1.5, adjusted=False):
    """Granice Tukeya; adjusted=True poszerza IQR o (1 + 0.1 ln(N/10)) (wyklad V, slajd 35)."""
    x = x.dropna()
    q1, q3 = x.quantile([0.25, 0.75])
    iqr = q3 - q1
    if adjusted:
        iqr *= 1 + 0.1 * np.log(len(x) / 10)
    return q1 - k * iqr, q3 + k * iqr


def outlier_summary(df, cols, log_cols=()):
    """Porownanie metod: Tukey k=1.5, k=3, Tukey skorygowany, 3 sigma (dla skali surowej lub log10)."""
    rows = []
    for col in cols:
        for scale in (["surowa", "log10"] if col in log_cols else ["surowa"]):
            x = df[col].dropna()
            if scale == "log10":
                x = np.log10(x[x > 0])
            n = len(x)
            methods = {
                "Tukey k=1.5": tukey_bounds(x, 1.5),
                "Tukey k=3": tukey_bounds(x, 3),
                "Tukey k=3 skoryg.": tukey_bounds(x, 3, adjusted=True),
                "3 sigma": (x.mean() - 3 * x.std(), x.mean() + 3 * x.std()),
            }
            for name, (lo, hi) in methods.items():
                k = int(((x < lo) | (x > hi)).sum())
                back = (lambda v: 10 ** v) if scale == "log10" else (lambda v: v)
                rows.append({"zmienna": col, "skala": scale, "metoda": name,
                             "dolna granica": back(lo), "gorna granica": back(hi),
                             "liczba": k, "%": round(100 * k / n, 2)})
    return pd.DataFrame(rows)


def add_outlier_flags(df, col, k=3, log=True):
    """Flaga obserwacji nietypowej (Tukey na skali log10 dla zmiennych silnie skosnych)."""
    x = np.log10(df[col].where(df[col] > 0)) if log else df[col]
    lo, hi = tukey_bounds(x, k)
    df[f"{col}_outlier"] = ((x < lo) | (x > hi)).fillna(False)
    return df


def winsorize(x, lower=0.01, upper=0.99):
    """Winsoryzacja na osobnej kopii (oryginal pozostaje bez zmian)."""
    lo, hi = x.quantile([lower, upper])
    return x.clip(lo, hi)


def lorenz_gini(values):
    v = np.sort(np.asarray(values, dtype=float))
    cum = np.cumsum(v) / v.sum()
    lorenz = np.insert(cum, 0, 0)
    n = len(v)
    gini = 1 - 2 * np.trapezoid(lorenz, dx=1 / n)
    return lorenz, gini


def rankings(players, n=10):
    cols = ["Username", "n_bets", "total_wagered_usd", "net_usd", "roi", "win_rate", "max_bet_usd"]
    return {
        "Najwięksi zwycięzcy": players.nlargest(n, "net_usd")[cols],
        "Najwięksi przegrani (pechowcy)": players.nsmallest(n, "net_usd")[cols],
        "Najwięcej postawionych USD": players.nlargest(n, "total_wagered_usd")[cols],
        "Najaktywniejsi (liczba zakładów)": players.nlargest(n, "n_bets")[cols],
    }


# --------------------------------------------------------------------------- braki danych
def missing_patterns(df, cols):
    """Wzorce brakow: kazda unikalna kombinacja (1 = brak) z liczebnoscia."""
    pat = df[cols].isna().astype(int)
    out = pat.value_counts().rename("liczba").reset_index()
    out["%"] = (100 * out["liczba"] / len(df)).round(3)
    return out


def missingness_vs_observed(df, indicator, by):
    """Odsetek brakow w zaleznosci od obserwowanej zmiennej (przeslanki MCAR / MAR / MNAR)."""
    return (df.assign(_na=df[indicator].isna())
              .groupby(by, observed=True)["_na"].agg(["size", "mean"])
              .rename(columns={"size": "n", "mean": f"odsetek brakow {indicator}"}))


def hot_deck(df, col, classes, seed=RNG_SEED):
    """Imputacja hot-deck: losowy dawca z tej samej klasy imputacyjnej. Zwraca kopie + flage."""
    rng = np.random.default_rng(seed)
    out = df[col].copy()
    for _, idx in df.groupby(classes, observed=True).groups.items():
        block = df.loc[idx, col]
        donors = block.dropna().to_numpy()
        missing = block.index[block.isna()]
        if len(missing) and len(donors):
            out.loc[missing] = rng.choice(donors, size=len(missing), replace=True)
    return out, df[col].isna() & out.notna()


# --------------------------------------------------------------------------- selekcja
def selections(bets, players):
    """Zbiory pod pytania badawcze: lista (pytania, plik, DataFrame, opis filtra).

    Gdy zbior to cala tabela, wskazujemy istniejacy plik zamiast zapisywac kopie.
    """
    seq = bets[(bets["bet_seq_nr"] > 1) & (bets["n_bets_player"] >= 5)]
    return [
        ("P1, P2, P9", "sel_first_bets.csv", players[players["n_bets"] > 3],
         "gracze z > 3 zakladami - mozna porownac 3 pierwsze zaklady z kolejnymi"),
        ("P3", "sel_cost_per_hour.csv", players[players["n_bets"] >= MIN_BETS_FOR_PLAYER_ANALYSIS],
         f"gracze z >= {MIN_BETS_FOR_PLAYER_ANALYSIS} zakladami - stabilniejszy szacunek kosztu godziny"),
        ("P4, P10", "bets.csv", bets,
         "wszystkie zaklady - zmienne kalendarzowe i kwoty w USD (agregat: time.csv)"),
        ("P5, P8", "sel_prev_bet.csv", seq,
         "zaklady majace poprzednika, u graczy z >= 5 zakladami"),
        ("P6", "players.csv", players, "wszyscy gracze - udzial w obrocie"),
        ("P7", "bets.csv", bets,
         "wszystkie zaklady; cashout_or_bust + cashout_censored (przegrana = cenzura prawostronna)"),
    ]


def selection_summary(bets, players):
    return pd.DataFrame([{"pytania": q, "plik": f, "filtr": d, "rekordy": len(df)}
                         for q, f, df, d in selections(bets, players)])


# --------------------------------------------------------------------------- slownik zmiennych
DICTIONARY = [
    # (zmienna, tabela, definicja, jednostka, poziom pomiaru, zrodlo)
    ("Id", "bets", "identyfikator rekordu (gracz x gra)", "-", "nominalny", "Kaggle"),
    ("GameID", "bets/games", "identyfikator gry (rosnie w czasie)", "-", "nominalny", "Kaggle"),
    ("Username", "bets/players", "nazwa gracza", "-", "nominalny", "Kaggle"),
    ("Bet", "bets", "stawka", "bit (1e-6 BTC)", "stosunkowy", "Kaggle"),
    ("CashedOut", "bets", "mnoznik wyplaty; NA = brak wyplaty (przegrana)", "x", "stosunkowy", "Kaggle"),
    ("Bonus", "bets", "premia procentowa od stawki; 0 dla przegranych (imputacja dedukcyjna)", "%", "stosunkowy", "Kaggle"),
    ("Profit", "bets", "zysk netto z wygranej (oryginal, NA dla przegranych)", "bit", "przedzialowy", "Kaggle"),
    ("BustedAt", "bets/games", "mnoznik crasha; 0 zrekodowane na 1.00 (instabust)", "x", "stosunkowy", "Kaggle"),
    ("BustedAt_raw", "bets/games", "oryginalna wartosc BustedAt", "x", "stosunkowy", "Kaggle"),
    ("play_dt", "bets", "znacznik czasu gry", "UTC", "przedzialowy", "PlayDate"),
    ("btc_usd", "bets", "dzienny kurs zamkniecia BTC-USD", "USD/BTC", "stosunkowy", "Yahoo Finance"),
    ("bet_btc / bet_usd", "bets", "stawka w BTC / USD", "BTC / USD", "stosunkowy", "Bet, btc_usd"),
    ("net_profit_bits / _usd", "bets", "wynik netto zakladu: Profit lub -Bet", "bit / USD", "przedzialowy", "Profit, Bet"),
    ("net_profit_imputed / bonus_imputed", "bets", "flaga imputacji dedukcyjnej", "0/1", "nominalny", "wyliczona"),
    ("profit_formula_diff", "bets", "Profit - wzor (kontrola zaokraglen)", "bit", "przedzialowy", "wyliczona"),
    ("is_win", "bets", "czy gracz wyplacil przed crashem", "0/1", "nominalny", "CashedOut"),
    ("is_instabust", "bets/games", "gra zakonczona natychmiast (BustedAt_raw = 0)", "0/1", "nominalny", "BustedAt"),
    ("hour / weekday / weekday_name", "bets", "godzina (UTC) / dzien tygodnia", "-", "przedzialowy / nominalny", "play_dt"),
    ("is_weekend / is_month_start / is_month_end", "bets", "sob-nd / dni 1-3 / ostatnie 3 dni miesiaca", "0/1", "nominalny", "play_dt"),
    ("part_of_day", "bets", "noc 0-5, rano 6-11, popoludnie 12-17, wieczor 18-23 (UTC)", "-", "porzadkowy", "hour"),
    ("payout_bits", "bets", "kwota zwrocona graczowi (Bet + net_profit_bits)", "bit", "stosunkowy", "wyliczona"),
    ("cashout_to_bust_ratio", "bets", "CashedOut / BustedAt - jak wczesnie wyplacono (wygrane)", "-", "stosunkowy", "wyliczona"),
    ("missed_multiplier", "bets", "BustedAt - CashedOut - niewykorzystany mnoznik (wygrane)", "x", "stosunkowy", "wyliczona"),
    ("early_cashout", "bets", "BustedAt >= 2 * CashedOut (wygrane)", "0/1", "nominalny", "wyliczona"),
    ("cashout_or_bust / cashout_censored", "bets", "mnoznik wyplaty lub dolna granica (BustedAt) przy przegranej + flaga cenzury", "x / 0/1", "stosunkowy / nominalny", "wyliczona"),
    ("n_players_in_game", "bets", "liczba graczy z tej gry w probce", "szt.", "stosunkowy", "wyliczona"),
    ("est_round_seconds", "bets", "szacowany czas rundy: ln(BustedAt)/0.00006 ms + empiryczny narzut", "s", "stosunkowy", "wyliczona"),
    ("bet_seq_nr / is_first_bet / is_first_k", "bets", "numer zaobserwowanego zakladu gracza / pierwszy / jeden z 3 pierwszych", "-", "porzadkowy / nominalny", "wyliczona"),
    ("prev_bet / prev_is_win / prev_net_profit_usd / prev_early_cashout / prev_cashed_out", "bets", "cechy poprzedniego zaobserwowanego zakladu gracza (NA dla pierwszego)", "rozne", "rozne", "wyliczona"),
    ("bet_change_ratio", "bets", "Bet / prev_bet", "-", "stosunkowy", "wyliczona"),
    ("win_streak_before / loss_streak_before", "bets", "dlugosc serii wygranych/przegranych konczacej sie na poprzednim zakladzie", "szt.", "stosunkowy", "wyliczona"),
    ("gap_games / gap_hours", "bets", "odstep od poprzedniego zaobserwowanego zakladu", "gry / h", "stosunkowy", "wyliczona"),
    ("cum_net_usd_before", "bets", "skumulowany bilans gracza przed zakladem", "USD", "przedzialowy", "wyliczona"),
    ("bet_rel_player_median", "bets", "stawka / mediana stawek gracza", "-", "stosunkowy", "wyliczona"),
    ("Bet_outlier / bet_usd_outlier", "bets", "flaga Tukey k=3 na log10", "0/1", "nominalny", "wyliczona"),
    ("n_bets / active_days / span_days / bets_per_active_day", "players", "aktywnosc gracza w okresie obserwacji", "szt. / dni", "stosunkowy", "agregat"),
    ("total_wagered_usd / mean,median,max,sd_bet_usd", "players", "obrot i statystyki stawek", "USD", "stosunkowy", "agregat"),
    ("net_usd / total_losses_usd / net_loss_usd / max_win_usd", "players", "bilans netto / suma strat / max(0,-bilans) / najwieksza wygrana", "USD", "przedzialowy / stosunkowy", "agregat"),
    ("win_rate / roi", "players", "odsetek wygranych / bilans / obrot", "-", "stosunkowy / przedzialowy", "agregat"),
    ("mean_cashout / median_cashout", "players", "srednia/mediana mnoznikow wyplat (NA gdy brak wygranych)", "x", "stosunkowy", "agregat"),
    ("mean_cashout_hd / mean_cashout_imputed", "players", "mean_cashout po imputacji hot-deck + flaga", "x / 0/1", "stosunkowy / nominalny", "imputacja"),
    ("first_bet_usd / first_bet_won / first_bet_net_usd", "players", "cechy pierwszego zaobserwowanego zakladu", "USD / 0/1", "rozne", "agregat"),
    ("first_k_* / rest_* / first_k_roi / rest_roi", "players", "wynik i obrot pierwszych 3 zakladow vs pozostalych", "USD / -", "przedzialowy", "agregat"),
    ("net_after_first_usd", "players", "bilans bez pierwszego zakladu", "USD", "przedzialowy", "agregat"),
    ("mean_bet_after_first_usd / bet_growth_after_first", "players", "srednia stawka po pierwszym zakladzie / jej iloraz do pierwszej stawki (NA przy 1 zakladzie)", "USD / -", "stosunkowy", "agregat"),
    ("share_weekend / modal_hour", "players", "udzial zakladow weekendowych / najczestsza godzina", "- / h", "stosunkowy / przedzialowy", "agregat"),
    ("est_hours_played / cost_per_hour_usd", "players", "szacowany czas gry / strata netto na godzine", "h / USD/h", "stosunkowy / przedzialowy", "agregat"),
    ("activity_tier", "players", "klasa aktywnosci: 1, 2-4, 5-19, 20-49, 50+ zakladow", "-", "porzadkowy", "n_bets"),
    ("volume_share / is_whale", "players", "udzial w obrocie / top 1% obrotu", "- / 0/1", "stosunkowy / nominalny", "agregat"),
    ("n_players_in_sample / n_wins / total_bet_usd / players_net_usd / house_net_usd", "games", "agregaty gry", "szt. / USD", "stosunkowy / przedzialowy", "agregat"),
]


def dictionary_table():
    return pd.DataFrame(DICTIONARY, columns=["zmienna", "tabela", "definicja", "jednostka",
                                             "poziom pomiaru", "zrodlo"])
