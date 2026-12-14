# Hazard internetowy na przykładzie Bustabit – przygotowanie i walidacja danych

**Przedmiot:** Przygotowanie i walidacja danych

| Imię i nazwisko | Nr indeksu |
|---|---|
| &nbsp; | &nbsp; |
| &nbsp; | &nbsp; |
| &nbsp; | &nbsp; |
| &nbsp; | &nbsp; |

## 1. Dane i cel

**Dane główne:** zbiór [Gambling Behavior – Bustabit](https://www.kaggle.com/datasets/kingabzpro/gambling-behavior-bustabit) (Kaggle, dane wtórne): {{num:n_records}} zakładów ({{num:n_cols}} kolumn) {{num:n_players}} graczy z okresu {{num:date_from}} – {{num:date_to}} (UTC). Bustabit to gra *crash*: mnożnik rośnie od 1,00×, a gracz wygrywa, jeśli wypłaci (*cash out*) przed losowym momentem wybuchu (*bust*). Wypłata to stawka × mnożnik + procentowy bonus.

| kolumna | znaczenie |
|---|---|
| `Id`, `GameID`, `Username` | identyfikatory zakładu, gry i gracza |
| `Bet` | stawka w bitach (1 bit = 10⁻⁶ BTC) |
| `CashedOut`, `Bonus`, `Profit` | mnożnik wypłaty, bonus (% stawki), zysk = `Bet·CashedOut + Bet·Bonus/100 − Bet`; `NA` przy przegranej |
| `BustedAt` | mnożnik, przy którym gra wybuchła |
| `PlayDate` | czas gry (ISO 8601, UTC) |

**Dane pomocnicze:** dzienny kurs BTC‑USD z Yahoo Finance (API, biblioteka `yfinance`, zapis w cache `data/external/btc_usd_daily.csv`). Pozwala przeliczyć stawki z bitów na USD po kursie z dnia gry.

**Cel.** Zgodnie z instrukcją przygotowujemy dane pod przyszłe modelowanie, **nie odpowiadamy** na pytania badawcze. Pytania, pod które dobieramy zmienne i rekordy (P1–P10): świeże konta (pierwsze 3 zakłady vs kolejne), wpływ pierwszego zakładu na bilans, koszt godziny gry względem „kina we dwoje”, kalendarz a stawki, wpływ wyniku poprzedniego zakładu na stawkę, koncentracja obrotu, zmienne związane z punktem wypłaty, zbyt wczesna wypłata a kolejny zakład, pierwszy wygrany zakład a kolejne stawki, godziny największych wygranych.

Cały proces odtwarza `python src/main.py` (moduły `data.py`, `features.py`, `analysis.py`; wyniki w `data/processed/`).

## 2. Ocena jakości danych

**Próbka, nie pełna historia.** Zbiór to losowa próbka rekordów gracz×gra: obejmuje tylko {{num:pct_games_covered}}% gier z zakresu `GameID` ({{num:n_games}} gier). Mediana odstępu między kolejnymi zaobserwowanymi zakładami gracza to {{num:median_gap_games}} gier, a tylko {{num:pct_adjacent_pairs}}% par przypada na sąsiednie rundy. {{num:players_1_bet}} graczy ma jeden zakład, a tylko {{num:players_20_bets}} ma ich co najmniej 20.

![Struktura próbki](img/sample_structure.png)

**Założenie grupy:** pierwszy zaobserwowany zakład gracza traktujemy jak jego pierwszy zakład w historii konta, a „poprzedni” zakład to poprzedni zaobserwowany. Agregaty gracza (obrót, bilans, czas gry) opisują więc próbkę jego zakładów, a wskaźniki względne (ROI, strata na godzinę) są przy losowym doborze nieobciążone.

* **Przydatność:** są stawki, wyniki, mnożniki i czas, a brakuje danych demograficznych, daty założenia konta i pełnych sekwencji zakładów (ogranicza to pytania o „pierwszy” i „poprzedni” zakład).
* **Aktualność:** 6 tygodni z 2016 r., jedna platforma. Wnioski dotyczą graczy Bustabit z tamtego okresu, nie hazardzistów w ogóle.
* **Porównywalność:** jedne zasady gry, jedna jednostka (bit), jedna strefa (UTC). Gracze są z różnych stref, więc godzina UTC nie jest lokalną porą dnia gracza.
* **Dokładność:** dane z automatycznego logu, bez błędów wpisu; wykryliśmy natomiast kodowanie `BustedAt = 0` i rozbieżności `Profit` (rozdz. 3). Sposób losowania próbki na Kaggle nie jest udokumentowany.

## 3. Czyszczenie i łączenie

Reguły poprawności (18 kontroli: klucze, duplikaty, zakresy, spójność `CashedOut ≤ BustedAt`, zgodność `Profit` ze wzorem, wspólny wzorzec braków) dały naruszenia tylko w trzech przypadkach:

{{table:validation_violations}}

Pozostałych 15 reguł: 0 naruszeń (brak duplikatów, `CashedOut` ≤ `BustedAt`, jeden `BustedAt` na grę).

**`BustedAt = 0`.** Mnożnik nie może być mniejszy niż 1,00×, ale kod występuje w {{num:instabust_n}} grach, czyli {{num:instabust_pct}}% gier, czyli niemal dokładnie 1 na 100, jak teoretyczny odsetek natychmiastowych porażek (*instabust*), i nigdy nie towarzyszy mu wygrana. To kod, nie błąd. Rekodujemy na 1,00, zachowując oryginał i flagę. Dwie wygrane przy `BustedAt = 1,00` są poprawne (wypłata 1,00× daje sam bonus).

```python
df["is_instabust"] = df["BustedAt_raw"] == 0
df.loc[df["is_instabust"], "BustedAt"] = 1.0
```

**`Profit` a wzór.** U {{num:profit_diff_n}} wygranych ({{num:profit_diff_pct}}%) różnica przekracza 0,02 bita, ale nie przekracza {{num:profit_diff_max_rel_pct}}% stawki i rośnie ze stawką: to zaokrąglenie `Bonus` do 2 miejsc. {{num:profit_in_tol_pct}}% rozbieżności mieści się w tej tolerancji. `Profit` z platformy uznajemy za prawdziwy, a różnicę zapisujemy w `profit_formula_diff`.

![Różnica Profit − wzór](img/profit_diff.png)

**Łączenie z kursem BTC.** Relacja wiele do jednego po dacie UTC. Kurs zamknięcia w okresie obserwacji to {{num:btc_min}}–{{num:btc_max}} USD (+{{num:btc_change_pct}}%), więc kurs z dnia gry jest dokładniejszy niż jeden stały. Złączenie kontrolują asercje:

```python
df = df.merge(btc[["date", "btc_usd"]], on="date", how="left", validate="many_to_one")
assert len(df) == n_before, "merge zmienil liczbe rekordow"
assert df["btc_usd"].notna().all(), "brak kursu BTC dla czesci dat"
```

## 4. Nowe zmienne

Powstały cztery tabele (`data/processed/`): `bets` ({{num:n_bets}} zakładów, {{num:n_new_cols}} nowych kolumn), `players` ({{num:n_players_table}}), `games` ({{num:n_games_table}}) i `time` (dzień tygodnia × godzina). Pełny słownik: `dictionary.csv`.

| grupa | zmienne |
|---|---|
| waluta | `bet_usd`, `net_profit_usd` (bit → USD po kursie z dnia gry) |
| wynik | `is_win`, `net_profit_bits` (Profit lub −Bet), `payout_bits` |
| kalendarz (UTC) | `hour`, `weekday`, `is_weekend`, `is_month_start/end`, `part_of_day` |
| ryzyko wypłaty | `early_cashout` (gra trwała ≥ 2× dłużej niż mnożnik wypłaty), `cashout_to_bust_ratio`, `cashout_or_bust` + `cashout_censored` |
| sekwencja gracza | numer zakładu, `is_first_k`, `prev_*`, `bet_change_ratio`, serie wygranych i przegranych, `gap_hours`, `cum_net_usd_before` |
| gracz | obrót, bilans, ROI, odsetek wygranych, wskaźniki pierwszych 3 zakładów vs reszty, `activity_tier`, `is_whale` (top 1% obrotu) |
| czas gry | `est_round_seconds`: `ln(BustedAt)/0,00006` ms z krzywej wzrostu mnożnika + empiryczny narzut |

**Czas gry (koszt godziny).** `GameID` rośnie o 1 z każdą grą, więc znamy średni czas jednej gry: {{num:sec_per_game}} s ({{num:games_per_hour}} gier/h), z czego {{num:overhead_s}} s to przerwa między rundami. Jako punkt odniesienia kosztu rozrywki przyjęliśmy „kino we dwoje”: {{num:cinema_usd}} USD (2 bilety po 8,65 USD + ok. 15 USD przekąsek) za ok. 2 h, czyli {{num:cinema_usd_h}} USD/h.

## 5. Eksploracja

{{table:describe_bets:zmienna,count,mean,std,25%,50%,75%,max,skosnosc}}

Wszystkie kwoty są silnie prawoskośne (średnia ≫ mediana: dla stawki 2 935 vs 20 bitów, skośność `bet_usd` = {{num:skew_bet_usd}}), więc opisujemy je kwartylami, a wykresy rysujemy w skali logarytmicznej. Stawki są w przybliżeniu log‑normalne, a {{num:pow10_pct}}% to potęgi dziesięciu w bitach (najczęstsza: {{num:mode_bet}} bit). `BustedAt` ma bardzo ciężki ogon (mediana 1,95×, maksimum 251 025×). {{num:win_pct}}% zakładów to wygrane (zwykle małe), a przegrana oznacza utratę całej stawki.

![Rozkłady](img/distributions.png)

![Profil godzinowy](img/hourly_profile.png)

Zależności sprawdzamy współczynnikiem Pearsona i Spearmana. Najsilniejsza jest zależność `CashedOut` od `prev_cashed_out` (Spearman {{num:corr_cashout_prev_spearman}} wobec Pearsona {{num:corr_cashout_prev_pearson}}), czyli gracze trzymają się „swojego” mnożnika. Zmienne kalendarzowe nie są monotonicznie związane ze stawką, ale nie wyklucza to zależności nieliniowych, więc zostają jako kategorie.

![Korelacje](img/correlations.png)

## 6. Obserwacje nietypowe, wartości ekstremalne, rankingi

Porównanie metod (liczba obserwacji nietypowych; skala surowa vs log10):

{{table:outliers_compact}}

Na skali surowej reguła Tukeya uznaje za odstające kilkanaście procent stawek (efekt skośności, nie błędów). Na skali log10 przy k = 3 nie ma ani jednej odstającej stawki w USD. 3σ zakłada normalność, więc nie nadaje się do tych rozkładów.

![Stawka: skala surowa i log10](img/outlier_boxplots.png)

**Decyzja: niczego nie usuwamy.** Wartości skrajne to prawdziwe zakłady (logi są spójne). Dodajemy flagi `Bet_outlier` i `bet_usd_outlier` (Tukey k = 3 na log10), żeby w modelach sprawdzić wrażliwość wyników.

**Wartości ekstremalne:**

{{table:extremes}}

**Ranking „hardcorowców”** (bilans i obrót w USD w okresie obserwacji):

{{table:rankings}}

**Koncentracja obrotu.** Gini = {{num:gini}}. Najaktywniejszy finansowo 1% graczy odpowiada za {{num:top1}}% obrotu, 5% za {{num:top5}}%, 10% za {{num:top10}}%.

![Krzywa Lorenza](img/lorenz.png)

## 7. Przekształcenia zmiennych

Zmienne w jednostkach ekonomicznych zostają, transformacje dodajemy osobno. Logarytm zmniejsza skośność stawek z {{num:skew_bet_usd}} do {{num:skew_log_bet}} (Box‑Cox: λ = {{num:lambda_boxcox}}, zbliżone do logarytmu, który jest prostszy w interpretacji). Bilans gracza (≥ 20 zakładów) może być ujemny, więc używamy Yeo‑Johnsona: skośność z {{num:skew_net_reg}} do {{num:skew_net_yj}}. Normalizacja jest liniowa i nie usuwa asymetrii, dlatego przed standaryzacją cech gracza najpierw logarytmujemy. Porę dnia dychotomizujemy z kategorią odniesienia *noc*.

![Transformacje](img/transformations.png)

## 8. Braki danych i imputacja

Braki występują **wyłącznie wspólnie** w `CashedOut`, `Bonus` i `Profit`: w {{num:na_n}} rekordach ({{num:na_pct}}%), czyli dokładnie dla zakładów bez wypłaty.

**Mechanizm.** To nie MCAR: odsetek braków `CashedOut` zależy od obserwowanego `BustedAt`.

{{table:missingness_by_bust}}

`Profit` i `Bonus` to braki strukturalne, bo przy przegranej wartości wynikają z reguł gry. `CashedOut` jest brakiem typu MNAR (cenzura prawostronna): nie widać go, bo zamierzony mnożnik był wyższy niż `BustedAt`. Wpisywanie w jego miejsce np. `BustedAt + 0,01` byłoby fikcją. Zostawiamy `NA` i dodajemy `cashout_or_bust` (dolna granica) oraz `cashout_censored`.

![Braki CashedOut a zmienne obserwowane](img/missingness_vs_observed.png)

**Imputacja dedukcyjna** (z flagami `bonus_imputed`, `net_profit_imputed`): przegrana ⇒ `Bonus = 0` i wynik netto = −`Bet`. To konieczne, bo analiza samych kompletnych rekordów widzi tylko wygrane: średni wynik netto to {{num:mean_profit_win_only}} bita, a po imputacji wszystkich zakładów {{num:mean_profit_all}} bita.

```python
df["Bonus"] = df["Bonus"].fillna(0.0)
df["net_profit_bits"] = df["Profit"].where(df["is_win"], -df["Bet"])
```

**Hot‑deck** dla `mean_cashout` gracza, nieznanego u {{num:nowin_n}} graczy ({{num:nowin_pct}}%), którzy w próbce ani razu nie wygrali. Dawca jest losowany z tej samej klasy `activity_tier` (ziarno 2016), wynik trafia do osobnej kolumny `mean_cashout_hd` z flagą `mean_cashout_imputed`.

```python
for _, idx in df.groupby(classes, observed=True).groups.items():   # skrot
    donors = df.loc[idx, col].dropna().to_numpy()
    out.loc[missing] = rng.choice(donors, size=len(missing), replace=True)
```

U {{num:nowin_below_pct}}% z nich imputowana wartość jest niższa niż najwyższy `BustedAt`, przy którym przegrali, a ich zamierzony mnożnik musiał być wyższy. Potwierdza to MNAR: hot‑deck od wygrywających **zaniża** mnożnik, więc kolumny należy używać ostrożnie i zawsze z flagą.

![Hot-deck](img/hot_deck.png)

Braki w cechach sekwencyjnych (pierwszy zakład gracza) i w cechach wypłaty (przegrane) są strukturalne, więc ich nie imputujemy.

## 9. Wybór zmiennych i rekordów

Rekordów nie usuwamy ze względu na oczekiwane wyniki; filtry wynikają z wymagań pytania (np. porównanie „pierwsze 3 zakłady vs reszta” wymaga więcej niż 3 zakładów). Identyfikatory (`Id`, `GameID`, `Username`) służą do kontroli i łączenia tabel, nie do modelowania.

{{table:selection}}

## 10. Ograniczenia

* Próbka zamiast pełnej historii: „pierwszy” i „poprzedni” zakład to zaobserwowany, a nie rzeczywisty (założenie grupy).
* Czas gry jest szacowany z krzywej mnożnika i średniej przerwy między rundami, a nie zmierzoną długością sesji.
* Godziny są w UTC, a gracze pochodzą z różnych stref.
* Kurs BTC jest dzienny, więc wahania śróddzienne nie są uwzględnione.
* `CashedOut` przegranych jest ocenzurowany (MNAR), a wartości po hot‑decku są zaniżone.
* Dane z 2016 r., jedna platforma.
