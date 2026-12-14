"""Uruchamia caly proces przygotowania danych: python src/main.py"""
import pandas as pd

import analysis as an
import build_report
import data
import features as ft
import figures
import tables as tb

OUT_DIR = data.ROOT / "data" / "processed"


def build():
    raw = data.load_raw()
    dates = pd.to_datetime(raw["PlayDate"]).dt.date
    btc = data.load_btc_price(dates.min() - pd.Timedelta(days=3), dates.max() + pd.Timedelta(days=3))

    bets = ft.add_bet_features(data.clean(raw, btc))
    for col in ["Bet", "bet_usd"]:
        bets = an.add_outlier_flags(bets, col, k=3, log=True)

    players = ft.player_table(bets)
    players["mean_cashout_hd"], players["mean_cashout_imputed"] = an.hot_deck(
        players, "mean_cashout", ["activity_tier"])

    return {"raw": raw, "btc": btc, "bets": bets, "players": players,
            "games": ft.game_table(bets), "time": ft.time_table(bets)}


def save(t):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name in ["bets", "players", "games", "time"]:
        t[name].to_csv(OUT_DIR / f"{name}.csv", index=False)
    for _, fname, df, _ in an.selections(t["bets"], t["players"]):
        if fname.startswith("sel_"):
            df.to_csv(OUT_DIR / fname, index=False)
    an.selection_summary(t["bets"], t["players"]).to_csv(OUT_DIR / "selection.csv", index=False)
    an.dictionary_table().to_csv(OUT_DIR / "dictionary.csv", index=False)


if __name__ == "__main__":
    tables = build()
    print(data.validation_checks(tables["raw"]).to_string(index=False))
    save(tables)
    figures.make_all(tables)
    tb.make_all(tables)
    build_report.build()
    for name in ["bets", "players", "games", "time"]:
        print(f"{name:8s} {tables[name].shape}")
    print(f"zapisano do {OUT_DIR}, wykresy do {figures.IMG_DIR}")
