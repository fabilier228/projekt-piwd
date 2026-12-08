# Bustabit – przygotowanie i walidacja danych: wytyczne metodyczne

Przedmiot: Przygotowanie i walidacja danych (dr Arkadiusz Kozłowski, UG).
Temat: Analiza ekonomicznych i behawioralnych aspektów hazardu internetowego na przykładzie platformy Bustabit.
Źródło: https://www.kaggle.com/datasets/kingabzpro/gambling-behavior-bustabit (`bustabit.csv`).

Dokument jest skrótem najważniejszych treści wykładów I–VI i instrukcji projektu. Definicje i zasady pochodzą z materiałów dydaktycznych; przykłady dotyczące Bustabit są propozycjami ich zastosowania, a nie dodatkowymi wymaganiami prowadzącego.

## 0. Cel i granice projektu

Przygotować i udokumentować dane do przyszłego modelowania statystycznego. Instrukcja wymaga pozyskania danych, oceny jakości, czyszczenia i porządkowania, eksploracji, przekształceń, analizy obserwacji nietypowych i braków oraz wyboru zmiennych i rekordów. **Nie odpowiadać ostatecznie na pytania badawcze, nie testować hipotez i nie budować docelowych modeli.** Analiza opisowa i eksploracyjna współzależności jest wymagana. Model do imputacji jest dopuszczalny, jeśli potrzebny do przygotowania danych.

Ustalone pytania badawcze:
- Czy częstotliwość uczestnictwa w grach jest związana z wysokością ponoszonych strat finansowych?
- Czy zachowania finansowe graczy różnią się zależnie od pory dnia i dnia tygodnia?
- Czy długość sesji gracza jest związana z wysokością ponoszonych strat?
- Czy wartość zakładów różni się zależnie od częstotliwości uczestnictwa w grach?

## 1. Pozyskanie i jakość danych (wykład I, slajdy 9–20, 25–31)

CRISP-DM: zrozumienie problemu → zrozumienie danych → przygotowanie danych. Proces jest iteracyjny, operacje można powtarzać i zmieniać ich kolejność. Wynikiem ma być zbiór nadający się do dalszej analizy i powtarzalny skrypt.

- Zrozumienie problemu: ustalić cele, pytania, dostępne zasoby, ograniczenia.
- Zrozumienie danych: opisać źródło, pochodzenie, sposób pozyskania, format, rozmiar, liczbę rekordów i cech, okres obserwacji, znaczenie i jednostki kolumn; zbadać rozkłady, związki i jakość.
- Przygotowanie danych: wybór przypadków i zmiennych, czyszczenie, wzbogacanie, transformacje, integracja i agregacja, formatowanie. Uzasadnić decyzje.

Cztery wymiary jakości:

- **Przydatność**: Dane odpowiadają potrzebom badania. Czy zawierają informacje potrzebne do ustalonych pytań?
- **Aktualność**: Odstęp między okresem, którego dotyczą dane, a ich udostępnieniem jest odpowiednio krótki w kontekście celu. Dane historyczne nie opisują automatycznie obecnego hazardu.
- **Porównywalność**: Spójność czasowa, geograficzna i dziedzinowa. Zweryfikować jednostki finansowe, strefę czasową i definicje cech.
- **Dokładność**: Bliskość informacji uzyskanej z danych do wartości prawdziwej. Sprawdzić błędy pomiaru, zapisu i reprezentacji.

Reprezentatywność oznacza odpowiedniość zbioru obserwacji do celu badania, nie samą dużą liczebność. Jedna platforma i ograniczony okres nie reprezentują automatycznie wszystkich hazardzistów. Błąd zmienny to losowe odchylenia, a systematyczny (bias) to obciążenie. Rzetelność oznacza powtarzalność pomiaru; trafność – zgodność pomiaru z badanym pojęciem. Aktywność nie jest diagnozą uzależnienia.

## 2. Czyszczenie i porządkowanie (wykład II, slajdy 2–16, 21–28)

Poziomy pomiaru:
- Nominalny: rozróżnianie kategorii bez porządku, np. `Username`, `GameID`, dzień tygodnia.
- Porządkowy: kategorie mają kolejność, np. niska/średnia/wysoka aktywność.
- Przedziałowy: można interpretować różnice, nie ilorazy; przykład wykładowy to wynik finansowy.
- Stosunkowy: interpretowalne ilorazy i naturalne zero, np. kwota zakładu, liczba gier, czas trwania.
- Zmienne skokowe mają przeliczalny zbiór wartości (liczba zakładów), ciągłe – dowolne wartości w przedziale (czas traktowany jako wielkość ciągła). Typ zapisu w programie nie przesądza o poziomie pomiaru.

Prostokątny układ: jeden wiersz = jedna jednostka statystyczna, jedna kolumna = jedna cecha, jedna komórka = jedna wartość. Każdy typ jednostki powinien mieć osobną tabelę. Przy agregacji, analogicznie do przykładu klientów i transakcji z wykładu, można wzbogacić tabelę graczy liczbą i sumą wartości ich zakładów.

Obowiązkowo zachować oryginalny CSV i dokonywać zmian kodem. Sprawdzić typy, dopuszczalne zakresy, logiczne związki między kolumnami, spójność tekstu, klucze i duplikaty. Zero nie jest oznaczeniem braku. Gdy błędnego wpisu nie można odtworzyć, oznaczyć go jako brak lub wyłączyć z uzasadnieniem. Nie usuwać prawidłowych powtarzających się zakładów tylko dlatego, że mają identyczne stawki.

Tabela kontroli według przykładu ze slajdu 27:

- Zmienna
- Typ
- Liczba unikatowych
- Liczba braków
- Minimum
- Maksimum

Dodać procent braków i poziom pomiaru. Dla kategorii minimum/maksimum oznaczyć jako nie dotyczy, jeśli brak sensownego porządku. Przy łączeniu tabel sprawdzić klucze, relacje 1:N i liczbę rekordów przed i po połączeniu.

## 3. Eksploracja danych (wykład III, slajdy 2–15, 18–49)

Badać rozkłady i współzależności na trzy sposoby: tabelaryczny (liczebności, częstości i tabele grupowe), parametryczny (średnia, mediana, odchylenie standardowe, minimum, maksimum, kwartyle, IQR, eksploracyjna korelacja), graficzny. Kwartet Anscombe’a pokazuje, że identyczne statystyki mogą ukrywać różne zależności; nie ograniczać się do współczynnika korelacji.

- **Jedna zmienna jakościowa**: Wykres słupkowy; słupki od zera; kategorie nominalne według częstości, porządkowe według kolejności; braki osobno; bez logarytmowania osi częstości.
- **Jedna zmienna ilościowa**: Histogram z przylegającymi słupkami i równą szerokością przedziałów; dobrać liczbę przedziałów do liczebności i kształtu rozkładu. Boxplot pokazuje medianę, Q1, Q3, wąsy i potencjalne obserwacje odstające.
- **Dwie ilościowe**: Scatter plot, np. liczba zakładów i wynik finansowy gracza. Przy nakładaniu punktów zmniejszyć ich rozmiar, zwiększyć przezroczystość lub użyć hexbin, gdzie kolor reprezentuje liczebność w komórce.
- **Ilościowa i jakościowa**: Boxplot lub violin plot według grup, np. wartość zakładu według pory dnia.
- **Dwie jakościowe**: Tabela kontyngencji, wykres słupkowy grupowany/skumulowany lub mozaikowy.

Q1 = 25. percentyl, Q3 = 75. percentyl, IQR = Q3 − Q1. Korelacja Pearsona opisuje zależność liniową, Spearmana – monotoniczną na podstawie rang (propozycja do eksploracji, nie test hipotez). Opisywać osie wraz z jednostkami, zachować spójną kolorystykę i czytelne skale. Unikać zbędnych ozdobników i wykresów 3D.

## 4. Ekstrakcja cech i transformacje (wykład IV, slajdy 2–15, 19–32, 38–40)

Ekstrakcja cech = wyliczanie nowych zmiennych z istniejących danych, aby dostarczyć użytecznych informacji. Wymaga wiedzy dziedzinowej. Przykłady z wykładu: dzień tygodnia, weekend, miesiąc, pora dnia, wskaźniki finansowe, porównania z poprzednim okresem, interakcje cech.

Dychotomizacja (one-hot/dummy encoding): z kategorii tworzy się zmienne binarne 0/1. W modelu z wyrazem wolnym pomija się jedną kategorię odniesienia, aby uniknąć pełnej współliniowości. Stosować tylko, gdy potrzebne do przyszłej metody. Nie kodować w ten sposób tysięcy nazw graczy. Dyskretyzacja (zamiana liczby na kategorie) osłabia skalę pomiarową i powoduje utratę informacji; zachować oryginalną zmienną.

Normalizacja usuwa różnice jednostek i rzędów wielkości. Jest liniowa i nie usuwa asymetrii. Transformacje potęgowe zmieniają kształt rozkładu i mogą zmienić korelację Pearsona.

- **Standaryzacja**: `z = (x - mean(x)) / sd(x)`; średnia 0, odchylenie standardowe 1.
- **Unitaryzacja**: `z = (x - mean(x)) / (max(x)-min(x))`; średnia 0, rozstęp 1.
- **Unitaryzacja zerowana (min-max)**: `z = (x - min(x)) / (max(x)-min(x))`; zakres [0,1].
- **Normalizacja pozycyjna**: `z = (x - median(x)) / MAD(x)`, gdzie `MAD = median(abs(x-median(x)))`; odporna na ekstremalne wartości.
- **Box-Cox**: Dla x > 0: `(x^lambda - 1)/lambda`, a dla lambda=0: `ln(x)`; parametr dobierany z danych w celu zbliżenia rozkładu do normalnego.
- **Yeo-Johnson**: Transformacja potęgowa dopuszczająca wartości ujemne i zero, np. dla podpisanego wyniku finansowego.

Praktyczne zalecenia: porównać histogramy przed i po transformacji; rozważyć logarytm dla dodatnich stawek lub Box-Cox, Yeo-Johnsona dla bilansu. Nie logarytmować bezpośrednio wartości niedodatnich; kontrolować zerowy mianownik (np. MAD=0). Zachować oryginalne jednostki ekonomiczne. Nie stosować wszystkich metod na siłę.

## 5. Obserwacje nietypowe (wykład V, slajdy 2–12, 21–35, 44–50)

Outlier to obserwacja znacząco różniąca się od typowych danych w jednym lub wielu wymiarach. Może być błędem, naturalnym ekstremum lub skutkiem odmiennego mechanizmu generującego dane. Anomalia może zależeć od kontekstu czasowego. Ekstremum nie jest dowodem błędu.

Reguła Tukeya (podstawowa propozycja dla Bustabit):

```
IQR = Q3 - Q1
L = Q1 - k * IQR
U = Q3 + k * IQR
outlier = x < L lub x > U
```

Wykład podaje k=1,5 (klasyczny boxplot) i k=3 (bardziej skrajne wartości). Stały próg nie uwzględnia liczebności, a skośność może powodować oznaczenie wielu prawidłowych obserwacji. Opcjonalna modyfikacja ze slajdu 35 zastępuje IQR przez `IQR * (1 + 0.1 * ln(N/10))`.

Zasada trzech odchyleń: `abs(x-mean(x)) > 3*sd(x)`; zakłada normalność typowych danych, więc nie jest dobrym automatycznym filtrem silnie skośnych stawek. Histogram pozwala wskazać bardzo rzadkie przedziały. LOF (opcjonalny) porównuje lokalną gęstość obserwacji z gęstością jej sąsiadów; wymaga sensownej skali cech.

Raportować granice, liczbę i procent oznaczonych obserwacji. Pozostawić prawidłowe ekstremalne stawki/straty; rozważyć medianę, kwartyle i Spearmana. Usunąć tylko z uzasadnieniem, np. nieodtwarzalny błąd. Winsoryzacja oznacza zastąpienie ekstremów najbliższymi wartościami uznanymi za typowe; ewentualnie wykonać na osobnej wersji, porównać statystyki przed/po. Nie zmieniać rzeczywistych strat bez powodu.

## 6. Braki danych i imputacja (wykład VI, slajdy 2–30)

Rozróżnić brak uzasadniony (wartość nie istnieje, np. nie doszło do wypłaty) od braku rzeczywistej, niezaobserwowanej wartości. Braki kodować jako NA/NaN, nie zero. Zbadać liczbę i odsetek braków oraz ich wzorce: pojedyncza cecha, wspólne braki wielu cech, monotoniczne, dowolne, cechy nieobserwowane wspólnie.

- MCAR: prawdopodobieństwo braku nie zależy od żadnej rejestrowanej cechy; kompletne dane można traktować jako losową próbkę.
- MAR: prawdopodobieństwo braku zależy od zaobserwowanych danych, nie od brakujących wartości.
- NMAR (MNAR): prawdopodobieństwo braku zależy od wartości brakujących; mechanizm nieignorowalny. Nie można pewnie rozstrzygnąć mechanizmu wyłącznie na podstawie samych braków.

- **Complete-case / available-case**: Użycie odpowiednio tylko kompletnych rekordów albo dostępnych wartości dla danej analizy; sprawdzić konsekwencje selekcji i liczebności.
- **Imputacja dedukcyjna**: Odtworzenie wartości z pewnych relacji logicznych, np. brakujący składnik znanej sumy. Preferowana, gdy wartość wynika jednoznacznie z reguł.
- **Hot-deck**: Losowa wartość od dawcy z tej samej próby; dla MAR dobierać dawców w możliwie homogenicznych klasach imputacyjnych.
- **Najbliższy sąsiad**: Wartość od najbardziej podobnej jednostki; przed liczeniem odległości doprowadzić cechy do porównywalności.
- **Imputacja regresyjna**: Oszacowanie brakującej cechy z pozostałych; może sztucznie wzmacniać zależności. Imputacja samą średnią jest niezalecana.

Imputacja nie jest rzeczywistą obserwacją. Zapisywać flagę imputacji, zachować wartości oryginalne i porównać rozkłady przed/po. Nie imputować identyfikatorów ani wyników finansowych bez uzasadnienia. Nie generować fikcyjnych braków w danych produkcyjnych.

## 7. Konkretne zastosowanie do Bustabit

Wstępny odczyt dostarczonego CSV: 50 000 rekordów, 9 kolumn, 4 149 unikatowych nazw graczy, okres 2016-10-31–2016-12-10 (znaczniki czasu z `Z`, UTC). Kolumny: `Id`, `GameID`, `Username`, `Bet`, `CashedOut`, `Bonus`, `Profit`, `BustedAt`, `PlayDate`. Braki wyłącznie w `CashedOut`, `Bonus`, `Profit`: dokładnie te same 21 266 rekordów (42,532%). `Bet`: minimum 1, mediana 20, średnia 2935,25, maksimum 1 000 000, w jednostkach źródłowych. Ponownie obliczyć te statystyki w skrypcie; nie wpisywać ich na sztywno.

Wspólne braki sugerują brak wypłaty przy przegranym zakładzie, ale należy to potwierdzić dokumentacją źródła i kontrolą spójności. Jeżeli potwierdzono utratę całej stawki, wynik netto tego zakładu = `-Bet` (dedukcyjne odtworzenie nowej cechy). Nie wpisywać fikcyjnego mnożnika `CashedOut`; brak może być strukturalny. Dla pozostałych rekordów sprawdzić, czy `Profit` jest już wynikiem netto i jak uwzględnia bonus; nie odejmować stawki ani dodawać bonusu dwukrotnie. Nie zakładać waluty bez potwierdzenia dokumentacji.

Proponowane jednostki i cechy (nazwy robocze, uzgodnić z grupą):

- **Zakłady**: `NetProfit`, `IsLoss`, godzina, dzień tygodnia, weekend, pora dnia; numer kolejnego zaobserwowanego zakładu po sortowaniu po graczu i czasie.
- **Gracze**: Liczba zakładów, liczba aktywnych dni, zakłady na aktywny dzień, suma stawek, średnia i mediana stawki, suma wyników netto, suma strat z przegranych zakładów, odsetek przegranych, wynik netto / suma stawek.
- **Sesje (warunkowo)**: Odstęp między obserwowanymi zakładami, identyfikator rekonstruowanej sesji, różnica między ostatnim a pierwszym znacznikiem czasu, liczba zakładów i suma wyników w sesji.

Rozróżnić bilans netto (suma podpisanych wyników), sumę strat (suma wartości bezwzględnych ujemnych wyników) i stratę netto gracza (max(0, -bilans)). Częstotliwość zdefiniować względem jasno określonego czasu obserwacji. Nie utożsamiać pierwszego zaobserwowanego zakładu z pierwszym w życiu konta. Nie ma pewności, że CSV obejmuje wszystkie zakłady; rekonstruowane sesje i przerwy nie są rzeczywistym czasem gry. Ewentualny próg przerwy jest założeniem grupy, wymaga uzasadnienia i analizy wrażliwości. Nie wymuszać analizy sesji, jeżeli dane nie są wystarczające.

## 8. Selekcja i produkty końcowe

Wybrać zmienne i rekordy potrzebne do przyszłych analiz, uzasadnić każde wykluczenie; porównać liczebność przed/po, zachować słownik cech z definicjami, jednostkami i sposobem obliczania. Nie wybierać danych na podstawie oczekiwanych wyników. Zachować identyfikatory techniczne dla kontroli, ale nie traktować ich jako zmiennych liczbowych do modelowania.

Oddać raport (działania, uzasadnienia, tabele, wykresy i interpretacje procesu przygotowania danych), opisany skrypt R i/lub Python, dane oryginalne i przekształcone. Prezentacja maksymalnie 10 minut, dyskusja 5 minut. Nie wymyślać wyników; wszystkie wartości wyliczać z dostępnych plików. Dobór metod ma wynikać z danych, nie z konieczności pokazania każdej techniki z wykładów.
