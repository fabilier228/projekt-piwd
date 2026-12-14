"""Wykresy do raportu - kazdy zapisywany jako PNG w report/img/."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from scipy import stats

import analysis as an
import data
import features as ft

IMG_DIR = data.ROOT / "report" / "img"

# paleta i styl: stala kolejnosc kolorow, cienka siatka
C1, C2, C3 = "#257de0", "#f47230", "#00b894"
GRAY, TEXT, TEXT2, GRID = "#9c9c9c", "#191919", "#666666", "#e6e6e6"
SEQ = LinearSegmentedColormap.from_list("seq_blue", ["#cce3fd", "#6aabf1", "#257de0", "#1757ac", "#0e3d7e"])
DIV = LinearSegmentedColormap.from_list("div_br", ["#1757ac", "#84b9f3", "#efefef", "#f39a9b", "#c62b2c"])
plt.rcParams.update({
    "figure.figsize": (9, 4), "figure.dpi": 110, "axes.prop_cycle": plt.cycler(color=[C1, C2, C3]),
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GRID,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "axes.labelcolor": TEXT2, "xtick.color": TEXT2, "ytick.color": TEXT2,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": TEXT, "font.size": 9,
    "lines.linewidth": 2, "patch.linewidth": 0,
})


def _save(fig, name):
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(IMG_DIR / f"{name}.png", bbox_inches="tight")
    plt.close(fig)


def _symlog(s, scale=1):
    return np.sign(s) * np.log10(1 + s.abs() * scale)


# --------------------------------------------------------------------------- 1-3: zrodlo i jakosc
def btc_price(raw, btc):
    d = pd.to_datetime(raw["PlayDate"]).dt.date
    b = btc[(btc["date"] >= d.min()) & (btc["date"] <= d.max())]
    x = pd.to_datetime(b["date"])
    fig, ax = plt.subplots(figsize=(9, 3.2))
    ax.fill_between(x, b["btc_low"], b["btc_high"], color=C1, alpha=0.15, label="zakres dzienny (low–high)")
    ax.plot(x, b["btc_usd"], color=C1, label="kurs zamknięcia")
    ax.set(title="Kurs BTC‑USD w okresie obserwacji", ylabel="USD za 1 BTC")
    ax.legend(frameon=False, loc="upper left")
    _save(fig, "btc_price")


def sample_structure(raw):
    per_user = raw.groupby("Username").size()
    gaps = raw.sort_values(["Username", "PlayDate"]).groupby("Username")["GameID"].diff().dropna()
    tiers = pd.cut(per_user, ft.ACTIVITY_BINS, labels=ft.ACTIVITY_LABELS).value_counts().sort_index()
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    axes[0].bar(tiers.index.astype(str), tiers.values, color=C1, width=0.6)
    axes[0].set(title="Gracze wg liczby zakładów w próbce", xlabel="liczba zakładów", ylabel="liczba graczy")
    axes[1].hist(np.log10(gaps), bins=40, color=C1)
    axes[1].set(title="Odstęp między kolejnymi zakładami gracza",
                xlabel="log10(liczba gier między zakładami)", ylabel="liczba par")
    fig.tight_layout()
    _save(fig, "sample_structure")


def profit_diff(raw):
    win = raw["CashedOut"].notna()
    diff = (raw["Profit"] - data.profit_formula(raw))[win]
    fig, ax = plt.subplots(figsize=(8, 3.2))
    ax.scatter(raw.loc[win, "Bet"], diff.abs(), s=4, alpha=0.25, color=C1)
    ax.set(xscale="log", yscale="symlog", title="Różnica Profit − wzór rośnie ze stawką (zaokrąglenie Bonus)",
           xlabel="stawka [bit, skala log]", ylabel="|różnica| [bit]")
    _save(fig, "profit_diff")


# --------------------------------------------------------------------------- 6: EDA
def distributions(bets):
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.5))
    ax = axes[0, 0]
    ax.hist(np.log10(bets["bet_usd"]), bins=50, color=C1)
    ax.set(title="Stawka", xlabel="log10(stawka [USD])", ylabel="liczba zakładów")
    ax = axes[0, 1]
    ax.hist(np.log10(bets["BustedAt"]), bins=60, color=C1)
    ax.set(title="Mnożnik crasha (BustedAt)", xlabel="log10(BustedAt)", ylabel="liczba zakładów")
    ax = axes[1, 0]
    ax.hist(np.log10(bets["CashedOut"].dropna()), bins=60, color=C1)
    ax.set(title="Mnożnik wypłaty (tylko wygrane)", xlabel="log10(CashedOut)", ylabel="liczba zakładów")
    ax = axes[1, 1]
    ax.hist(_symlog(bets["net_profit_usd"], 100), bins=60, color=C1)
    ax.set(title="Wynik netto zakładu", xlabel="sign·log10(1 + |wynik| · 100)  [USD, skala symetryczna-log]",
           ylabel="liczba zakładów")
    fig.tight_layout()
    _save(fig, "distributions")


def categorical_counts(bets):
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.4))
    for ax, col, title in [(axes[0], "part_of_day", "Pora dnia (UTC)"), (axes[1], "weekday_name", "Dzień tygodnia"),
                           (axes[2], "is_win", "Wynik zakładu")]:
        vc = bets[col].value_counts(sort=False)
        if col == "is_win":
            vc = vc.rename({True: "wygrana", False: "przegrana"}).sort_values(ascending=False)
        ax.bar(vc.index.astype(str), vc.values, color=C1, width=0.6)
        ax.set(title=title, ylabel="liczba zakładów")
    fig.tight_layout()
    _save(fig, "categorical_counts")


def bet_by_calendar(bets):
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.6), sharey=True)
    for ax, col, lab in [(axes[0], "part_of_day", "pora dnia (UTC)"), (axes[1], "weekday_name", "dzień tygodnia")]:
        cats = bets[col].cat.categories
        vals = [np.log10(bets.loc[bets[col] == c, "bet_usd"]) for c in cats]
        parts = ax.violinplot(vals, showmedians=True, showextrema=False)
        for pc in parts["bodies"]:
            pc.set_facecolor(C1)
            pc.set_alpha(0.35)
        parts["cmedians"].set_color(TEXT)
        ax.set_xticks(range(1, len(cats) + 1), cats)
        ax.set(xlabel=lab, ylabel="log10(stawka [USD])")
    axes[0].set_title("Stawka wg pory dnia")
    axes[1].set_title("Stawka wg dnia tygodnia")
    fig.tight_layout()
    _save(fig, "bet_by_calendar")


def hourly_profile(bets):
    h = bets.groupby("hour").agg(n=("Id", "size"), median_bet=("bet_usd", "median"),
                                 q75_bet=("bet_usd", lambda s: s.quantile(.75)),
                                 max_win=("net_profit_usd", "max"))
    fig, axes = plt.subplots(3, 1, figsize=(10, 7), sharex=True)
    axes[0].bar(h.index, h["n"], color=C1, width=0.7)
    axes[0].set(title="Liczba zakładów wg godziny (UTC)", ylabel="zakłady")
    axes[1].plot(h.index, h["median_bet"], color=C1, marker="o", ms=4, label="mediana")
    axes[1].plot(h.index, h["q75_bet"], color=C2, marker="o", ms=4, label="Q3")
    axes[1].set(title="Stawka wg godziny", ylabel="USD")
    axes[1].legend(frameon=False, ncol=2)
    axes[2].bar(h.index, h["max_win"], color=C1, width=0.7)
    axes[2].set(title="Największa wygrana netto wg godziny (P10)", ylabel="USD", xlabel="godzina UTC")
    axes[2].set_xticks(range(0, 24, 2))
    fig.tight_layout()
    _save(fig, "hourly_profile")


def time_heatmap(time_agg):
    heat = time_agg.pivot(index="weekday_name", columns="hour", values="n_bets")
    fig, ax = plt.subplots(figsize=(11, 3.2))
    im = ax.imshow(heat, aspect="auto", cmap=SEQ)
    ax.set_yticks(range(len(heat.index)), heat.index)
    ax.set_xticks(range(0, 24, 2), range(0, 24, 2))
    ax.set(title="Liczba zakładów: dzień tygodnia × godzina UTC", xlabel="godzina UTC")
    ax.grid(False)
    fig.colorbar(im, ax=ax, label="liczba zakładów", shrink=0.8)
    _save(fig, "time_heatmap")


def scatter_pairs(bets, players):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    ax = axes[0]
    ax.scatter(players["n_bets"], players["net_usd"], s=6, alpha=0.3, color=C1)
    ax.set(xscale="log", yscale="symlog", title="Gracze: liczba zakładów a bilans netto",
           xlabel="liczba zakładów (log)", ylabel="bilans netto [USD, symlog]")
    ax.axhline(0, color=GRAY, lw=0.8)
    ax = axes[1]
    w = bets[bets["is_win"]]
    hb = ax.hexbin(np.log10(w["bet_usd"]), np.log10(w["CashedOut"]), gridsize=40, cmap=SEQ, mincnt=1, bins="log")
    ax.set(title="Wygrane: stawka a mnożnik wypłaty (P7)", xlabel="log10(stawka [USD])", ylabel="log10(CashedOut)")
    ax.grid(False)
    fig.colorbar(hb, ax=ax, label="liczba zakładów (log)")
    fig.tight_layout()
    _save(fig, "scatter_pairs")


def correlations(bets):
    num = ["bet_usd", "CashedOut", "BustedAt", "net_profit_usd", "hour", "day_of_month", "n_players_in_game",
           "bet_seq_nr", "cum_net_usd_before", "gap_hours", "bet_rel_player_median", "prev_cashed_out"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6), sharey=True, gridspec_kw={"wspace": 0.05})
    for ax, method in zip(axes, ["pearson", "spearman"]):
        c = bets[num].corr(method=method)
        im = ax.imshow(c.where(~np.eye(len(num), dtype=bool)), cmap=DIV, vmin=-1, vmax=1)
        ax.set_xticks(range(len(num)), num, rotation=60, ha="right")
        ax.set_yticks(range(len(num)), num)
        ax.set_title(f"Korelacja {method.capitalize()}")
        ax.grid(False)
        for i in range(len(num)):
            for j in range(len(num)):
                if i != j and abs(c.iloc[i, j]) >= 0.3:
                    ax.text(j, i, f"{c.iloc[i, j]:.2f}", ha="center", va="center", fontsize=7, color=TEXT)
    fig.colorbar(im, ax=axes, shrink=0.8, label="współczynnik korelacji")
    _save(fig, "correlations")


# --------------------------------------------------------------------------- 7-8: transformacje, outliery
def transformations(bets, players):
    reg = players[players["n_bets"] >= an.MIN_BETS_FOR_PLAYER_ANALYSIS]
    bc_bet, lam_bet = stats.boxcox(bets["bet_usd"])
    yj_net, lam_net = stats.yeojohnson(reg["net_usd"])
    log_bet = np.log10(bets["bet_usd"])
    pairs = [(bets["bet_usd"], log_bet, "stawka [USD]", "log10(stawka)"),
             (bets["bet_usd"], bc_bet, "stawka [USD]", f"Box-Cox (λ={lam_bet:.3f})"),
             (reg["net_usd"], yj_net, "bilans gracza ≥20 zakładów [USD]", f"Yeo-Johnson (λ={lam_net:.3f})")]
    fig, axes = plt.subplots(2, 3, figsize=(13, 6))
    for j, (before, after, t1, t2) in enumerate(pairs):
        axes[0, j].hist(before, bins=60, color=GRAY)
        axes[0, j].set(title=f"przed: {t1}", ylabel="liczebność")
        axes[1, j].hist(after, bins=60, color=C1)
        axes[1, j].set(title=f"po: {t2}", ylabel="liczebność")
    fig.tight_layout()
    _save(fig, "transformations")


def outlier_boxplots(bets):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3))
    for ax, (x, t) in zip(axes, [(bets["bet_usd"], "stawka [USD] – skala surowa"),
                                 (np.log10(bets["bet_usd"]), "log10(stawka [USD])")]):
        ax.boxplot(x, vert=False, widths=0.5, flierprops=dict(marker="o", ms=2, alpha=0.3, markeredgecolor=C1),
                   medianprops=dict(color=C2, lw=2))
        ax.set(title=t, yticks=[])
    fig.tight_layout()
    _save(fig, "outlier_boxplots")


def lorenz(players):
    lor, gini = an.lorenz_gini(players["total_wagered_usd"])
    fig, ax = plt.subplots(figsize=(5, 4.5))
    ax.plot(np.linspace(0, 1, len(lor)), lor, color=C1, label=f"krzywa Lorenza (Gini = {gini:.3f})")
    ax.plot([0, 1], [0, 1], color=GRAY, lw=1, label="równy podział")
    ax.set(title="Koncentracja obrotu graczy", xlabel="skumulowany odsetek graczy",
           ylabel="skumulowany odsetek obrotu")
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1))
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1))
    ax.legend(frameon=False)
    _save(fig, "lorenz")


# --------------------------------------------------------------------------- 9: braki i imputacja
def missing_matrix(raw):
    smp = raw.sample(400, random_state=an.RNG_SEED).sort_values("CashedOut", na_position="last")
    fig, ax = plt.subplots(figsize=(9, 2.6))
    ax.imshow(smp.isna().T.astype(int), aspect="auto", interpolation="nearest",
              cmap=LinearSegmentedColormap.from_list("na", ["#efefef", C1]))
    ax.set_yticks(range(raw.shape[1]), raw.columns)
    ax.set_xticks([])
    ax.grid(False)
    ax.set(title="Macierz braków (losowe 400 rekordów; niebieski = brak)", xlabel="rekordy")
    _save(fig, "missing_matrix")


def missingness_vs_observed(raw):
    tmp = raw.assign(
        bust_bin=pd.cut(raw["BustedAt"].replace(0, 1), [1, 1.01, 1.5, 2, 3, 5, 10, 100, np.inf], right=False),
        bet_bin=pd.qcut(raw["Bet"], 5, duplicates="drop").cat.rename_categories(
            lambda iv: f"{iv.left:,.0f}–{iv.right:,.0f}"),
        hour=pd.to_datetime(raw["PlayDate"]).dt.hour)
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.4), sharey=True)
    for ax, (t, col) in zip(axes, [("mnożnik crasha (BustedAt)", "bust_bin"), ("kwintyl stawki [bit]", "bet_bin"),
                                   ("godzina UTC", "hour")]):
        d = an.missingness_vs_observed(tmp, "CashedOut", col)
        ax.bar(d.index.astype(str), d.iloc[:, 1], color=C1, width=0.6)
        ax.set(xlabel=t)
        ax.tick_params(axis="x", rotation=45)
        ax.yaxis.set_major_formatter(mtick.PercentFormatter(1))
    axes[0].set_ylabel("odsetek braków CashedOut")
    fig.suptitle("Odsetek braków CashedOut w zależności od zmiennych obserwowanych",
                 fontweight="bold", color=TEXT)
    fig.tight_layout()
    _save(fig, "missingness_vs_observed")


def deductive_imputation(bets):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.3), sharex=True)
    axes[0].hist(_symlog(bets["Profit"].dropna()), bins=60, color=GRAY)
    axes[0].set(title="przed: Profit (tylko wygrane)", ylabel="liczebność")
    axes[1].hist(_symlog(bets["net_profit_bits"]), bins=60, color=C1)
    axes[1].set(title="po: net_profit_bits (wszystkie zakłady)")
    for ax in axes:
        ax.set_xlabel("sign·log10(1+|wynik| [bit])")
    fig.tight_layout()
    _save(fig, "deductive_imputation")


def hot_deck(bets, players):
    nowin = players[players["mean_cashout_imputed"]].set_index("Username")
    lower = bets[~bets["is_win"]].groupby("Username")["BustedAt"].max().reindex(nowin.index)
    bins = np.linspace(0, 2.2, 50)
    fig, ax = plt.subplots(figsize=(8, 3.3))
    ax.hist(np.log10(players.loc[~players["mean_cashout_imputed"], "mean_cashout"]), bins=bins,
            histtype="step", color=C1, lw=2, label="obserwowane", density=True)
    ax.hist(np.log10(nowin["mean_cashout_hd"]), bins=bins, histtype="step", color=C2, lw=2,
            label="imputowane (hot-deck)", density=True)
    ax.hist(np.log10(lower), bins=bins, histtype="step", color=GRAY, lw=1.5, density=True,
            label="dolna granica u imputowanych (max BustedAt przegranych)")
    ax.set(title="Średni mnożnik wypłaty gracza: przed i po imputacji", xlabel="log10(mnożnik)", ylabel="gęstość")
    ax.legend(frameon=False)
    _save(fig, "hot_deck")


# --------------------------------------------------------------------------- 10: selekcja (P3)
def cost_per_hour(players):
    reg = players[players["n_bets"] >= an.MIN_BETS_FOR_PLAYER_ANALYSIS]
    ref = np.log10(1 + ft.CINEMA_COST_PER_HOUR)
    fig, ax = plt.subplots(figsize=(8, 3.3))
    ax.hist(_symlog(reg["cost_per_hour_usd"]), bins=50, color=C1)
    ax.axvline(ref, color=C2, lw=2)
    ax.text(ref, ax.get_ylim()[1] * 0.92, "  kino we dwoje", color=TEXT)
    ax.set(title=f"Strata netto na godzinę gry (gracze z ≥ {an.MIN_BETS_FOR_PLAYER_ANALYSIS} zakładami)",
           xlabel="sign·log10(1+|USD/h|)   (ujemne = zysk gracza)", ylabel="liczba graczy")
    _save(fig, "cost_per_hour")


# --------------------------------------------------------------------------- calosc
def make_all(t):
    """t - slownik tabel z main.build()."""
    raw, btc, bets, players, time_agg = t["raw"], t["btc"], t["bets"], t["players"], t["time"]
    btc_price(raw, btc)
    sample_structure(raw)
    profit_diff(raw)
    distributions(bets)
    categorical_counts(bets)
    bet_by_calendar(bets)
    hourly_profile(bets)
    time_heatmap(time_agg)
    scatter_pairs(bets, players)
    correlations(bets)
    transformations(bets, players)
    outlier_boxplots(bets)
    lorenz(players)
    missing_matrix(raw)
    missingness_vs_observed(raw)
    deductive_imputation(bets)
    hot_deck(bets, players)
    cost_per_hour(players)
