"""Nowe zmienne: poziom zakladu, gracza, gry oraz agregaty czasowe."""
import numpy as np
import pandas as pd

FIRST_K = 3                 # ile pierwszych (zaobserwowanych) zakladow traktujemy jako "swieze konto"
EARLY_CASHOUT_FACTOR = 2    # wczesna wyplata: gra trwala co najmniej 2x dluzej niz mnoznik wyplaty
GROWTH_RATE_PER_MS = 0.00006  # Bustabit v1: mnoznik = e^(0.00006 * t[ms])
PART_OF_DAY = pd.CategoricalDtype(["noc", "rano", "popoludnie", "wieczor"], ordered=True)
WEEKDAYS_PL = ["pon", "wt", "sr", "czw", "pt", "sob", "nd"]
ACTIVITY_BINS = [0, 1, 4, 19, 49, np.inf]
ACTIVITY_LABELS = ["1", "2-4", "5-19", "20-49", "50+"]
WHALE_QUANTILE = 0.99       # "wieloryb" = top 1% graczy wg sumy postawionych USD

# punkt odniesienia dla pytania 3 ("czy hazard jest drozszy niz kino we dwoje")
# srednia cena biletu w USA w 2016 r. = 8.65 USD (NATO); 2 bilety + przekaski ok. 15 USD; seans ok. 2 h
CINEMA_DATE_USD = 2 * 8.65 + 15
CINEMA_DATE_HOURS = 2.0
CINEMA_COST_PER_HOUR = CINEMA_DATE_USD / CINEMA_DATE_HOURS


# --------------------------------------------------------------------------- czas trwania rundy
def growth_seconds(busted_at):
    """Czas od startu rundy do crasha wynikajacy z krzywej wzrostu mnoznika."""
    return np.log(busted_at.clip(lower=1.0)) / GROWTH_RATE_PER_MS / 1000


def round_timing(df):
    """Empiryczny sredni czas jednej gry (z ciaglosci GameID w czasie) i narzut miedzy rundami."""
    games = df.drop_duplicates("GameID")
    span_s = (games["play_dt"].max() - games["play_dt"].min()).total_seconds()
    sec_per_game = span_s / (games["GameID"].max() - games["GameID"].min())
    overhead = sec_per_game - growth_seconds(games["BustedAt"]).mean()
    return {"sec_per_game": sec_per_game, "games_per_hour": 3600 / sec_per_game,
            "overhead_s": overhead}


# --------------------------------------------------------------------------- poziom zakladu
def add_bet_features(df):
    df = df.sort_values(["Username", "play_dt", "GameID"]).reset_index(drop=True)
    t = df["play_dt"]

    # kalendarz (UTC)
    df["hour"] = t.dt.hour
    df["weekday"] = t.dt.weekday
    df["weekday_name"] = pd.Categorical(t.dt.weekday.map(dict(enumerate(WEEKDAYS_PL))),
                                        categories=WEEKDAYS_PL, ordered=True)
    df["is_weekend"] = df["weekday"] >= 5
    df["day_of_month"] = t.dt.day
    df["is_month_start"] = df["day_of_month"] <= 3
    df["is_month_end"] = df["day_of_month"] > t.dt.days_in_month - 3
    df["part_of_day"] = pd.cut(df["hour"], [-1, 5, 11, 17, 23],
                               labels=PART_OF_DAY.categories).astype(PART_OF_DAY)

    # wynik i ryzyko
    df["payout_bits"] = df["Bet"] + df["net_profit_bits"]
    df["cashout_to_bust_ratio"] = df["CashedOut"] / df["BustedAt"]
    df["missed_multiplier"] = df["BustedAt"] - df["CashedOut"]
    df["early_cashout"] = (df["BustedAt"] >= EARLY_CASHOUT_FACTOR * df["CashedOut"]).where(df["is_win"])
    # dla przegranych zamierzony mnoznik jest ocenzurowany: wiemy tylko, ze > BustedAt
    df["cashout_or_bust"] = df["CashedOut"].fillna(df["BustedAt"])
    df["cashout_censored"] = ~df["is_win"]

    # kontekst gry
    df["n_players_in_game"] = df.groupby("GameID")["Id"].transform("size")
    timing = round_timing(df)
    df["est_round_seconds"] = growth_seconds(df["BustedAt"]) + timing["overhead_s"]

    # sekwencja zakladow gracza (zalozenie: pierwszy zaobserwowany = pierwszy w historii konta)
    g = df.groupby("Username", sort=False)
    df["bet_seq_nr"] = g.cumcount() + 1
    df["n_bets_player"] = g["Id"].transform("size")
    df["is_first_bet"] = df["bet_seq_nr"] == 1
    df["is_first_k"] = df["bet_seq_nr"] <= FIRST_K
    df["prev_bet"] = g["Bet"].shift()
    df["prev_is_win"] = g["is_win"].shift()
    df["prev_net_profit_usd"] = g["net_profit_usd"].shift()
    df["prev_early_cashout"] = g["early_cashout"].shift()
    df["prev_cashed_out"] = g["CashedOut"].shift()
    df["bet_change_ratio"] = df["Bet"] / df["prev_bet"]
    df["gap_games"] = df["GameID"] - g["GameID"].shift()
    df["gap_hours"] = (t - g["play_dt"].shift()).dt.total_seconds() / 3600
    df["cum_net_usd_before"] = g["net_profit_usd"].cumsum() - df["net_profit_usd"]
    df["bet_rel_player_median"] = df["Bet"] / g["Bet"].transform("median")

    # serie wygranych/przegranych zakonczone na poprzednim zakladzie
    run_id = (df["is_win"] != g["is_win"].shift()).cumsum()
    run_len = df.groupby(run_id).cumcount() + 1
    df["win_streak_before"] = run_len.where(df["is_win"], 0).groupby(df["Username"]).shift()
    df["loss_streak_before"] = run_len.where(~df["is_win"], 0).groupby(df["Username"]).shift()
    return df


# --------------------------------------------------------------------------- poziom gracza
def player_table(bets):
    b = bets.assign(
        loss_usd=bets["net_profit_usd"].clip(upper=0).abs(),
        first_k_net=bets["net_profit_usd"].where(bets["is_first_k"]),
        first_k_bet=bets["bet_usd"].where(bets["is_first_k"]),
        rest_net=bets["net_profit_usd"].where(~bets["is_first_k"]),
        rest_bet=bets["bet_usd"].where(~bets["is_first_k"]),
    )
    g = b.groupby("Username")
    p = g.agg(
        n_bets=("Id", "size"),
        first_dt=("play_dt", "min"),
        last_dt=("play_dt", "max"),
        active_days=("date", "nunique"),
        total_wagered_usd=("bet_usd", "sum"),
        mean_bet_usd=("bet_usd", "mean"),
        median_bet_usd=("bet_usd", "median"),
        max_bet_usd=("bet_usd", "max"),
        sd_bet_usd=("bet_usd", "std"),
        net_usd=("net_profit_usd", "sum"),
        total_losses_usd=("loss_usd", "sum"),
        max_win_usd=("net_profit_usd", "max"),
        win_rate=("is_win", "mean"),
        mean_cashout=("CashedOut", "mean"),
        median_cashout=("CashedOut", "median"),
        share_weekend=("is_weekend", "mean"),
        modal_hour=("hour", lambda h: h.mode().iloc[0]),
        est_hours_played=("est_round_seconds", lambda s: s.sum() / 3600),
        first_k_net_usd=("first_k_net", "sum"),
        first_k_wagered_usd=("first_k_bet", "sum"),
        rest_net_usd=("rest_net", lambda s: s.sum(min_count=1)),
        rest_wagered_usd=("rest_bet", lambda s: s.sum(min_count=1)),
    )
    first = bets[bets["is_first_bet"]].set_index("Username")
    p["first_bet_usd"] = first["bet_usd"]
    p["first_bet_won"] = first["is_win"]
    p["first_bet_net_usd"] = first["net_profit_usd"]

    p["span_days"] = (p["last_dt"] - p["first_dt"]).dt.total_seconds() / 86400
    p["bets_per_active_day"] = p["n_bets"] / p["active_days"]
    p["net_loss_usd"] = (-p["net_usd"]).clip(lower=0)
    p["roi"] = p["net_usd"] / p["total_wagered_usd"]
    p["first_k_roi"] = p["first_k_net_usd"] / p["first_k_wagered_usd"]
    p["rest_roi"] = p["rest_net_usd"] / p["rest_wagered_usd"]
    p["net_after_first_usd"] = p["net_usd"] - p["first_bet_net_usd"]
    after = bets[~bets["is_first_bet"]].groupby("Username")["bet_usd"].mean()
    p["mean_bet_after_first_usd"] = after.reindex(p.index)
    p["bet_growth_after_first"] = p["mean_bet_after_first_usd"] / p["first_bet_usd"]
    p["cost_per_hour_usd"] = -p["net_usd"] / p["est_hours_played"]
    p["activity_tier"] = pd.cut(p["n_bets"], ACTIVITY_BINS, labels=ACTIVITY_LABELS, ordered=True)
    p["volume_share"] = p["total_wagered_usd"] / p["total_wagered_usd"].sum()
    p["is_whale"] = p["total_wagered_usd"] >= p["total_wagered_usd"].quantile(WHALE_QUANTILE)
    return p.reset_index()


# --------------------------------------------------------------------------- poziom gry i czasu
def game_table(bets):
    g = bets.groupby("GameID")
    games = g.agg(
        play_dt=("play_dt", "first"), BustedAt=("BustedAt", "first"),
        BustedAt_raw=("BustedAt_raw", "first"), is_instabust=("is_instabust", "first"),
        hour=("hour", "first"), weekday_name=("weekday_name", "first"),
        n_players_in_sample=("Id", "size"), n_wins=("is_win", "sum"),
        total_bet_usd=("bet_usd", "sum"), players_net_usd=("net_profit_usd", "sum"),
        max_win_usd=("net_profit_usd", "max"),
    ).reset_index()
    games["house_net_usd"] = -games["players_net_usd"]
    return games


def time_table(bets):
    """Agregat godzina x dzien tygodnia (pytania 4 i 10)."""
    return (bets.groupby(["weekday_name", "hour"], observed=True)
                .agg(n_bets=("Id", "size"),
                     mean_bet_usd=("bet_usd", "mean"),
                     median_bet_usd=("bet_usd", "median"),
                     total_wagered_usd=("bet_usd", "sum"),
                     players_net_usd=("net_profit_usd", "sum"),
                     max_win_usd=("net_profit_usd", "max"),
                     mean_busted_at=("BustedAt", "mean"),
                     win_rate=("is_win", "mean"))
                .reset_index())
