## opis i wymagania projektu

### tresc zadania

Proszę przeprowadzić i udokumentować proces przygotowania danych. Proces ten powinien obejmować zagadnienia przedstawiane na wykładzie i ćwiczeniach. W szczególności powinien on obejmować następujące elementy: 

Samodzielne pozyskanie danych (ze źródła pierwotnego lub wtórnego); 
Ocenę jakości danych (w tym ocenę źródła danych, przydatności danych, możliwości uogólnienia wniosków z przyszłej analizy danych); 
Czyszczenie i porządkowanie danych (w tym łączenie danych z różnych źródeł) 
Eksploracyjną analizę danych (w tym badanie rozkładów zmiennych, badanie współzależności między zmiennymi; w sposób tabelaryczny, parametryczny i graficzny) 
Przekształcanie zmiennych (w tym dodawanie nowych, użytecznych zmiennych) 
Analizę danych nietypowych 
Analizę braków danych (w tym analizę wzorców braków danych, imputację brakujących wartości) 
Wybór zmiennych i rekordów do przykładowej analizy 
Szczegółowy temat projektu powinien być ustalany samodzielnie przez grupę. Temat ten może być dowolny, pod warunkiem, że nie jest bardzo daleki od kwestii społecznych/ekonomicznych.  

W ramach projektu proszę sformułować pytania badawcze, ale nie należy na nie odpowiadać, a jedynie przygotować dane, które będą mogły być w przyszłości wykorzystane do budowania modeli statystycznych, które na te pytania by odpowiadały.  

W ramach jednego projektu można przygotować jeden lub kilka zbiorów danych (na ten sam temat).  

Źródło surowych danych może być dowolne. W przypadku danych wtórnych można korzystać z repozytoriów danych nieoficjalnych, takich jak www.kaggle.com, archive.ics.uci.edu, a także repozytoriów danych z badań naukowych (np. data.mendeley.com). Bazy danych oficjalnych instytucji (krajowych urzędów statystycznych, międzynarodowych organizacji itp.) mogą być tu mniej przydatne, gdyż zwykle zawierają dane oczyszczone i uporządkowane (niemniej mogą się przydać jako dane pomocnicze oraz do analizy braków i obserwacji nietypowych). 

### dataset

Link: https://www.kaggle.com/datasets/kingabzpro/gambling-behavior-bustabit
Plik: docs/bustabit.csv

Link sluzy jako ogolny opis i prawdziwe zrodlo pochodzenia danych

### pytania badawcze, zalozenia, zmienne 

1. Czy "swieze konta" maja szczescie - tzn czy pierwsze kilka zakladow (np. 3) wypada z reguly lepiej niz kolejne?
2. Czy pierwszy zaklad na nowym koncie decyduje o dalszych "losach" - zaleznosc miedzy pierwszym zakladem a ogolnym koncowym balansem
3. Ile kosztuje godzina emocji - hazard jako zakup rozrywki, czy gra jest drozsza niz wyjscie do kina z kobieta
4. Czy stawki poszczegolnych graczy sa uzaleznione od daty - koniec/poczatek miesiaca, dzien tygodnia, godzina
5. Czy przegrana/wygrana w poprzedniej sklania do podniesienia stawki - czy seria przegranych/wygranych powoduje wieksze stawki
6. Czy istnieje grupa graczy, ktora odpowaida za wiekszosc pieniedzy na platformie
7. Czy zmienna jest skorelowana z punktem cashoutu
8. Czy zbyt wczesna wyplata w danej rundzie (cashout np 2.3, a bustedat 7) sprawi ze w nastepnej rundzie gracz przetrzyma dluzej
9. Czy pierwze zaklad wygrany sklania do wiekszych nastepnych betow
10. W jakich godzinach padaja najwieksze wygrane

zmienne:
zamienic date na kalendarzowe
zaproponuj zmienne

## produkty koncowe projektu

### Skrypt

skrypt pythonowy (lub podzielony na moduly) ktory zaimportuje dane z pliku lub za pomoca api, przygotuje i zwaliduje dane, uzupelni luki, nastepnie wyliczy odpowiednie wartosci

### Raport (prezentacja)

Raport - plik html, ktory ma zawierac fragmenty kodu oraz potrzebne wykresy potrzebne do dobrego zwizualizowania. Oprocz tego powinien dobrze opisac proces od poczatku do konca, czym byl dataset, poczatkowe problemy, proces myslowy i zalozenia

## dodatkowe informacje

- katalog docs zawiera zebrane do kupy informacje na ktorych mozna sie opierac i przykladowe raporty
- kwota betowana jest podana w bitsach (1/1000000 bitcoina) - trzeba stworzyc zmienna ktora odzwierciedli na podstawie daty bet w dolarach
- powinny sie znalezc gdzie wartosci extremalne w projekcie
- podstawowe statystyki
- ranking najwiekszych hardcorow (najwieksi zwyciezcy i najbardziej pechowi)
- zaproponuj potencjalne zmienne dla tego datasetu
