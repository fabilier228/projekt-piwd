"""Tabele do raportu - zapisywane jako CSV w report/tables/ (zbiory wynikowe sa w data/processed/)."""
import json

import numpy as np
import pandas as pd
from scipy import stats

import analysis as an
import data
import features as ft

TABLES_DIR = data.ROOT / "report" / "tables"


def describe_plus(df, cols):
    d = df[cols].describe(percentiles=[.25, .5, .75]).T
    d["IQR"] = d["75%"] - d["25%"]
    d["skosnosc"] = df[cols].skew()
    d["kurtoza"] = df[cols].kurt()
    return d.rename_axis("zmienna").reset_index()


def sample_summary(raw):
    per_game = raw.groupby("GameID").size()
    per_user = raw.groupby("Username").size()
    gid_span = raw["GameID"].max() - raw["GameID"].min() + 1
    gaps = raw.sort_values(["Username", "PlayDate"]).groupby("Username")["GameID"].diff().dropna()
    return pd.Series({
        "rekordy": len(raw),
        "gracze": raw["Username"].nunique(),
        "gry w probce": raw["GameID"].nunique(),
        "zakres GameID (gry rozegrane w okresie)": gid_span,
        "% gier z zakresu obecnych w probce": 100 * raw["GameID"].nunique() / gid_span,
        "srednio graczy z probki na gre": per_game.mean(),
        "mediana odstepu (w grach) miedzy kolejnymi zakladami gracza": gaps.median(),
        "pary kolejnych zakladow gracza w sasiednich grach": (gaps == 1).sum(),
        "% takich par": 100 * (gaps == 1).mean(),
        "gracze z 1 zakladem": (per_user == 1).sum(),
        f"gracze z >= {an.MIN_BETS_FOR_PLAYER_ANALYSIS} zakladami": (per_user >= an.MIN_BETS_FOR_PLAYER_ANALYSIS).sum(),
    }).rename_axis("miara").reset_index(name="wartosc")


def rankings_table(players, n=5):
    """Najwieksi zwyciezcy i przegrani (hardcorowcy)."""
    r = an.rankings(players, n=n)
    return pd.concat([r[k].assign(ranking=k) for k in ["Najwięksi zwycięzcy", "Najwięksi przegrani (pechowcy)"]]
                     )[["ranking", "Username", "n_bets", "total_wagered_usd", "net_usd", "roi", "win_rate"]]


def missingness_by_bust(raw):
    bust_bin = pd.cut(raw["BustedAt"].replace(0, 1), [1, 1.01, 1.5, 2, 3, 5, 10, 100, np.inf], right=False)
    out = an.missingness_vs_observed(raw.assign(bust_bin=bust_bin), "CashedOut", "bust_bin")
    out.index = out.index.astype(str)
    return out.rename_axis("BustedAt").reset_index()


def extremes_table(bets, n=3):
    cols = ["Username", "GameID", "bet_usd", "CashedOut", "BustedAt", "net_profit_usd"]
    games = bets.drop_duplicates("GameID")
    parts = {"najwyzsze stawki": bets.nlargest(n, "bet_usd"),
             "najwyzsze mnozniki crasha": games.nlargest(n, "BustedAt"),
             "najwyzsze mnozniki wyplaty": bets.nlargest(n, "CashedOut"),
             "najwieksze wygrane": bets.nlargest(n, "net_profit_usd"),
             "najwieksze straty": bets.nsmallest(n, "net_profit_usd")}
    return pd.concat([d[cols].assign(kategoria=k) for k, d in parts.items()])[["kategoria"] + cols]


def outliers_compact(df, cols, log_cols):
    """Liczba obserwacji nietypowych: wiersz = zmienna x skala, kolumna = metoda."""
    order = ["Tukey k=1.5", "Tukey k=3", "Tukey k=3 skoryg.", "3 sigma"]
    return (an.outlier_summary(df, cols, log_cols=log_cols)
              .pivot_table(index=["zmienna", "skala"], columns="metoda", values="liczba", sort=False)[order]
              .astype(int).reset_index())


def pl(v, d=0):
    """Liczba w formacie polskim: spacja jako separator tysiecy, przecinek dziesietny."""
    return f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def key_numbers(t):
    """Liczby wstawiane do tekstu raportu (jako gotowe napisy)."""
    raw, btc, bets, players, games = t["raw"], t["btc"], t["bets"], t["players"], t["games"]
    d = pd.to_datetime(raw["PlayDate"]).dt.date
    b = btc[(btc["date"] >= d.min()) & (btc["date"] <= d.max())]["btc_usd"]
    g_raw = raw.drop_duplicates("GameID")
    ss = sample_summary(raw).set_index("miara")["wartosc"]
    win = raw["CashedOut"].notna()
    diff = (raw["Profit"] - data.profit_formula(raw))[win]
    rel = diff.abs() / raw.loc[win, "Bet"]
    tol = diff <= 0.00005 * raw.loc[win, "Bet"] + 0.01
    timing = ft.round_timing(bets)
    p10 = np.log10(bets["Bet"])
    _, gini = an.lorenz_gini(players["total_wagered_usd"])
    srt = players["total_wagered_usd"].sort_values(ascending=False)
    top = {q: 100 * srt.head(max(1, int(len(srt) * q / 100))).sum() / srt.sum() for q in (1, 5, 10)}
    nowin = players[players["mean_cashout_imputed"]].set_index("Username")
    lower = bets[~bets["is_win"]].groupby("Username")["BustedAt"].max().reindex(nowin.index)
    reg = players[players["n_bets"] >= an.MIN_BETS_FOR_PLAYER_ANALYSIS]
    log_bet = np.log10(bets["bet_usd"])
    _, lam_bc = stats.boxcox(bets["bet_usd"])
    yj, _ = stats.yeojohnson(reg["net_usd"])
    return {
        "corr_cashout_prev_pearson": pl(bets["CashedOut"].corr(bets["prev_cashed_out"]), 2),
        "corr_cashout_prev_spearman": pl(bets["CashedOut"].corr(bets["prev_cashed_out"], method="spearman"), 2),
        "skew_bet_usd": pl(bets["bet_usd"].skew(), 1), "skew_log_bet": pl(log_bet.skew(), 2),
        "lambda_boxcox": pl(lam_bc, 2), "skew_net_reg": pl(reg["net_usd"].skew(), 1),
        "skew_net_yj": pl(pd.Series(yj).skew(), 2),
        "n_records": pl(len(raw)), "n_cols": raw.shape[1], "n_players": pl(raw["Username"].nunique()),
        "n_games": pl(raw["GameID"].nunique()), "date_from": str(d.min()), "date_to": str(d.max()),
        "pct_games_covered": pl(ss["% gier z zakresu obecnych w probce"], 1),
        "median_gap_games": pl(ss["mediana odstepu (w grach) miedzy kolejnymi zakladami gracza"]),
        "pct_adjacent_pairs": pl(ss["% takich par"], 2),
        "players_1_bet": pl(ss["gracze z 1 zakladem"]),
        "players_20_bets": pl(ss[f"gracze z >= {an.MIN_BETS_FOR_PLAYER_ANALYSIS} zakladami"]),
        "na_n": pl((~win).sum()), "na_pct": pl(100 * (~win).mean(), 1),
        "btc_min": pl(b.min()), "btc_max": pl(b.max()), "btc_change_pct": pl(100 * (b.max() / b.min() - 1), 1),
        "instabust_n": pl((g_raw["BustedAt"] == 0).sum()), "instabust_pct": pl(100 * (g_raw["BustedAt"] == 0).mean(), 2),
        "bust1_wins": pl(((raw["BustedAt"] == 1) & win).sum()),
        "profit_diff_n": pl((diff.abs() > 0.02).sum()), "profit_diff_pct": pl(100 * (diff.abs() > 0.02).mean(), 1),
        "profit_diff_max_rel_pct": pl(100 * rel.max(), 4), "profit_in_tol_pct": pl(100 * tol.mean(), 1),
        "n_bets": pl(len(bets)), "n_new_cols": len([c for c in bets.columns if c not in raw.columns]),
        "sec_per_game": pl(timing["sec_per_game"], 1), "games_per_hour": pl(timing["games_per_hour"]),
        "overhead_s": pl(timing["overhead_s"], 1),
        "pow10_pct": pl(100 * (p10 == p10.round()).mean()), "mode_bet": pl(bets["Bet"].mode()[0]),
        "win_pct": pl(100 * bets["is_win"].mean()),
        "bet_outliers": pl(bets["bet_usd_outlier"].sum()),
        "mean_profit_win_only": pl(bets["Profit"].mean(), 1), "mean_profit_all": pl(bets["net_profit_bits"].mean(), 1),
        "gini": pl(gini, 3), "top1": pl(top[1], 1), "top5": pl(top[5], 1), "top10": pl(top[10], 1),
        "nowin_n": pl(len(nowin)), "nowin_pct": pl(100 * len(nowin) / len(players), 1),
        "nowin_below_pct": pl(100 * (nowin["mean_cashout_hd"] < lower).mean()),
        "n_players_table": pl(len(players)), "n_games_table": pl(len(games)),
        "cinema_usd": pl(ft.CINEMA_DATE_USD, 2), "cinema_usd_h": pl(ft.CINEMA_COST_PER_HOUR, 2),
    }


def make_all(t):
    """t - slownik tabel z main.build()."""
    raw, bets, players = t["raw"], t["bets"], t["players"]
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    vc = data.validation_checks(raw)
    tabs = {
        "sample_summary": sample_summary(raw),
        "control_table": data.control_table(raw),
        "validation_checks": vc,
        "validation_violations": vc[vc["liczba naruszen"] > 0],
        "describe_bets": describe_plus(bets, ["Bet", "bet_usd", "CashedOut", "Bonus", "BustedAt",
                                              "net_profit_usd", "n_players_in_game"]),
        "describe_players": describe_plus(players, ["n_bets", "active_days", "total_wagered_usd",
                                                    "median_bet_usd", "net_usd", "roi", "win_rate",
                                                    "mean_cashout", "est_hours_played"]),
        "outliers_bets": an.outlier_summary(bets, ["bet_usd", "BustedAt", "CashedOut"],
                                            log_cols=["bet_usd", "BustedAt", "CashedOut"]),
        "outliers_compact": outliers_compact(bets, ["bet_usd", "BustedAt", "CashedOut"],
                                             ["bet_usd", "BustedAt", "CashedOut"]),
        "selection": an.selection_summary(bets, players),
        "outliers_players": an.outlier_summary(players, ["n_bets", "total_wagered_usd", "net_usd"],
                                               log_cols=["n_bets", "total_wagered_usd"]),
        "rankings": rankings_table(players),
        "missing_patterns": an.missing_patterns(raw, list(raw.columns)),
        "missingness_by_bust": missingness_by_bust(raw),
        "extremes": extremes_table(bets),
    }
    for name, df in tabs.items():
        df.to_csv(TABLES_DIR / f"{name}.csv", index=False)
    (data.ROOT / "report" / "key_numbers.json").write_text(
        json.dumps(key_numbers(t), ensure_ascii=False, indent=1), encoding="utf-8")
