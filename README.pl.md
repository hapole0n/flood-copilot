<div align="center">

[English](README.md) | **Polski**

<img src="docs/assets/banner.webp" alt="Flood copilot: rzeka wzbiera godzina po godzinie, a kolejność miejsc zmienia się razem z wielkością zbiornika" width="840">

[![CI](https://github.com/hapole0n/flood-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/flood-copilot/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-000080?style=flat-square&logo=python&logoColor=white&labelColor=111111)
![Dane: Copernicus](https://img.shields.io/badge/dane-Copernicus-008080?style=flat-square&labelColor=111111)

</div>

Pieniędzy wystarczy na jeden nowy zbiornik przeciwpowodziowy na rzece. Które miejsce zbadać najpierw? Flood copilot
odtwarza godzina po godzinie niż Boris (wrzesień 2024) na Nysie Kłodzkiej, wstawia nową retencję w każde możliwe miejsce
i układa je według tego, ile modelowanego ryzyka usuwa milion euro. Przy 10 mln m³ pierwszy jest **Kamieniec Ząbkowicki:
o 11 % mniej modelowanego ryzyka na całej rzece**. Gdy sześć danych (deszcz, próg, ludzie, majątek,
wrażliwość, koszt) myli się każda nawet o 20 %, zostaje pierwszy w 73
próbach na 100.

W modelu płynie za mało wody: największy przepływ dobowy jest **o 23 do 36 % niższy niż na czterech wodowskazach** na tej rzece.

> **To prototyp z hackathonu, a nie system ostrzegania.** Pokazuje jedną minioną powódź za pomocą prostego modelu. W czasie
> powodzi słuchaj IMGW, RCB i służb ratunkowych.

<div align="center">
<img src="docs/assets/team.webp" alt="Siedem osób na scenie hackathonu CASSINI we Wrocławiu: Dmytro i ja w żółtych koszulkach oraz organizatorzy wydarzenia" width="840">
</div>

Dmytro i ja (żółte koszulki) z organizatorami wydarzenia, Wrocław, kwiecień 2026. Nasz zespół Irrigator (Oleh Kropyva, Ihor Paukov,
Dmytro Verheles, Vladyslav Mytrofanov) zajął **5. miejsce na 21 zespołów** na hackathonie CASSINI „Space for Water”. [Film demonstracyjny zespołu](https://www.youtube.com/watch?v=VRYYEZ5DVx0) pokazuje wersję z hackathonu.

## Powódź godzina po godzinie

<div align="center">
<img src="docs/assets/storm.webp" alt="Mapa rzeki od 12 do 18 września 2024 i przepływ w Kamieńcu bez zbiornika oraz z nową retencją 10 mln m³" width="840">
</div>

Szerokość rzeki to przepływ w modelu, a kolor czerwony oznacza przekroczony próg danego odcinka. Kreski to deszcz z tej
godziny. Po prawej widać, jak nowa retencja w Kamieńcu ścina szczyt fali, a potem oddaje wodę. Mapa nie pokazuje, które
tereny zostały zalane.

To samo można przeklikać w jednym pliku HTML, który działa bez internetu: `flood-copilot report` albo `report.html` z
[wydania](https://github.com/hapole0n/flood-copilot/releases/tag/v1.0.0).

### Czy rzeka w modelu przypomina prawdziwą

<div align="center">
<img src="docs/assets/gauges.png" alt="Wykres: największy przepływ dobowy w modelu i na czterech wodowskazach, model jest niższy o 23 do 36 procent" width="760">
</div>

Tylko z grubsza. Archiwum wodowskazów podaje jedną wartość na dobę, dlatego porównuję ją ze średnią dobową z modelu. Wszystkie
cztery wartości są zaniżone: Skorogoszcz o 23 %, Nysa o 25 %, Bardo o 27 %, Kłodzko o 36 %. Gdy zamiast doby kalendarzowej wezmę
najlepsze 24 godziny z rzędu, różnica nadal wynosi od 21 do 31 %. Prawdziwy szczyt godzinowy był wyższy od wartości dobowej i nie
ma go w danych.

Wartości 707 m³/s dla Kłodzka nie odczytałem z archiwum. Obliczyłem ją wstecz z progu, który nasz program ustawił na 72 %
zmierzonej wartości. Żadnego parametru modelu godzinowego nie dopasowywałem do wodowskazów. Wiem o jednym braku: model pomija
wodę, która płynęła w rzece przed deszczem. To wyjaśnia najwyżej część różnicy, przyczyny reszty nie znam.

## Wyniki

Nowa retencja 10 mln m³, niż Boris:

| Miejsce | Usunięte punkty ryzyka | Udział w ryzyku całej rzeki | Koszt, zgrubnie | Punkty na milion euro | Największy przepływ na miejscu, m³/s |
|---|---|---|---|---|---|
| **Kamieniec Ząbkowicki** | 15,6 | 11,0 % | 35 mln € | 0,45 | z 771 na 583 |
| Biała Lądecka | 17,3 | 12,2 % | 56 mln € | 0,31 | z 336 na 160 |
| Górna Nysa Kłodzka | 6,6 | 4,6 % | 55 mln € | 0,12 | z 200 na 73 |

Biała Lądecka usuwa więcej ryzyka. Kamieniec jest pierwszy tylko dlatego, że kosztuje mniej, a oba koszty to zgrubne szacunki.
Każdy procent ryzyka na tej stronie odnosi się do tej samej sumy: ryzyka wszystkich ośmiu odcinków bez nowej retencji.

**Odpowiedź zależy od wielkości zbiornika.** Przy 5 i 10 mln m³ pierwszy jest Kamieniec. Przy 25 mln minimalnie wygrywa górna
Nysa, a przy 50 mln Biała Lądecka.

<div align="center">
<img src="docs/assets/trust.png" alt="Wykres: jak często każde miejsce jest pierwsze, gdy dane mylą się o 10 i 20 procent" width="760">
</div>

Każdy słupek to 1000 prób. Deszcz, próg, liczba ludzi, majątek, wrażliwość i koszt dostają na każdym odcinku własny losowy
błąd. Przy 25 mln m³ o kolejności dwóch miejsc decyduje niemal przypadek i program powinien o tym mówić.

Co jeszcze zmienia pierwsze miejsce przy 10 mln m³:

- Gdy odpływ jest o jedną piątą mniejszy, pierwsza jest Biała Lądecka, a przy odpływie mniejszym o 10 % nic się nie zmienia.
  Model różni się od wodowskazów o więcej niż jedną piątą, ale w drugą stronę, bo brakuje mu wody. Przy odpływie większym o 10
  do 80 % Kamieniec zostaje pierwszy.
- Prędkość fali od 1 do 3 m/s niczego nie zmienia.
- Kamieniec traci pierwsze miejsce, jeśli ludzi i majątku jest tam naprawdę mniej niż 47 % tego, co wpisaliśmy.

## Dlaczego 11 %, a nie 39 %

Na hackathonie pokazaliśmy 47,6 % dla tego samego miejsca, tej samej powodzi i tej samej retencji. Był to udział w ryzyku od
Kamieńca w dół rzeki, a dla całej rzeki wychodzi 38,5 %. Uruchomiłem tamten kod jeszcze raz i daje dokładnie te liczby. Są błędne,
bo **wielkość zbiornika nie miała wpływu na szczyt fali**.

Gdy w Kamieńcu pojawiała się jakakolwiek nowa retencja, kod obcinał szczyt do stałego przepływu 548 m³/s, czyli 90 % progu. Nie
sprawdzał, czy woda powyżej tej wartości zmieści się w zbiorniku. Potem mnożył wynik przez współczynnik poprawkowy odcinka, 0,549,
i wychodziło 301 m³/s. Zbiornik o pojemności 1000 m³ obniżał falę z 846 m³/s do tych samych 301 co zbiornik na 10 albo 50 mln m³.
Model miał też wzór, który uwzględnia objętość. Sam ten wzór dałby 792 m³/s.

<div align="center">
<img src="docs/assets/two_models.png" alt="Wykres: w starym modelu 1000 m³ i 10 mln m³ tak samo obniżają szczyt z 846 do 301 m³/s. W modelu godzinowym 1000 m³ niczego nie zmienia, a 10 mln m³ obniża go z 771 do 583" width="760">
</div>

Model godzinowy liczy wodę. Żeby przepuścić najwyżej 301 m³/s, zbiornik w Kamieńcu musiałby pomieścić 56 mln m³. Z 10 mln
da się zejść najwyżej do 583 m³/s, i to pod warunkiem, że obsługa zna z góry całą powódź i od początku dobrze ustawi
odpływ. W tym modelu 11 % to więc także górna granica.

```mermaid
flowchart LR
    rain["ERA5-Land<br/>deszcz z każdej godziny"] --> runoff["Odpływ<br/>metoda SCS"]
    wet["Wilgotna gleba<br/>GloFAS, ERA5-Land"] --> runoff
    runoff --> unit["Hydrogram jednostkowy<br/>jak szybko woda dociera do rzeki"]
    unit --> route["Metoda Muskingum<br/>8 odcinków, 4 istniejące zbiorniki"]
    new["Nowa retencja<br/>3 miejsca, 5 do 100 mln m³"] --> route
    route --> risk["Punkty ryzyka<br/>przepływ, objętość, ludzie, majątek"]
    risk --> rank["Ranking<br/>punkty na milion euro"]
    errors["1000 prób<br/>z błędnymi danymi"] --> rank
```

Odpływ z nowego zbiornika wyznacza bisekcja: szukam najmniejszego stałego przepływu, przy którym woda ponad nim jeszcze
mieści się w zbiorniku ([hydrograph.py](src/flood_decision/hydrograph.py)). Wszystkie warianty liczą się naraz jako
tablice NumPy, dlatego tysiąc prób dla jednej wielkości trwa kilka sekund.

## Co poszło nie tak i co zmieniłem

| Co było źle | Co zrobiłem |
|---|---|
| Kod obcinał szczyt do stałego przepływu bez względu na wielkość zbiornika: 1000 m³ obniżało 846 m³/s do 301, tak samo jak 10 mln m³ | Zatrzymana woda musi się zmieścić w zbiorniku. Testy sprawdzają, że nic nie znika ani nie przybywa |
| W pierwszym porównaniu z wodowskazami zestawiłem szczyt jednej godziny z modelu z wartością dobową i wyszło 9 do 20 % za mało | Doby porównuję z dobami: 23 do 36 % za mało |
| Moje pierwsze procenty miały dla każdego miejsca inną podstawę, ryzyko w dół rzeki od niego | Podstawa jest jedna, cała rzeka, a obok stoją punkty |
| Model trafiał w cztery wodowskazy, bo każdy odcinek miał własny współczynnik poprawkowy, od 0,1 do 2,95, dobrany na tej samej powodzi | Nie ma współczynników, a różnice są pokazane |
| „96,5 % stabilności”: w próbach wszystkie miejsca myliły się w tę samą stronę, co prawie nie zmienia kolejności | Każdy odcinek dostaje własny błąd: 73 % przy 20 % |
| Progi przy czterech wodowskazach to 72 % największego przepływu dobowego z tej samej powodzi. Do niej dopasowaliśmy też wrażliwość sześciu z ośmiu odcinków, dla Lewina Brzeskiego z 1,20 na 1,54 | Zostały, ale sprawdziłem też wcześniejsze progi i wrażliwość: Kamieniec jest wtedy pierwszy przy 5, 10 i 25 mln m³ |
| „153 500 chronionych osób” to wszyscy ludzie w modelu w dół rzeki, także ci, dla których nic się nie zmienia | Liczą się tylko odcinki, które schodzą poniżej progu |
| 62 000 osób w Kamieńcu obejmuje korzyść dla miast niżej, a te miasta są policzone drugi raz na swoich odcinkach | Nie poprawiłem, bo nie mam lepszej liczby. Wynik 47 % powyżej pokazuje, ile to znaczy |
| W siedmiu z ośmiu plików pogodowych jest temperatura gleby zamiast wody w glebie. Tam wilgotność pochodzi z GloFAS, a dla górnej Nysy z ERA5-Land | Nie poprawiłem, jest w ograniczeniach |

## Uruchomienie

```bash
git clone https://github.com/hapole0n/flood-copilot
cd flood-copilot
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

flood-copilot rank --size 10     # tabela z wynikami
flood-copilot gauges             # model i wodowskazy
flood-copilot report             # outputs/report.html
flood-copilot results            # wszystkie liczby z tej strony, results.json, około minuty
pytest                           # 37 testów
```

Ranking z hackathonu bez zmian: `python -m flood_decision.cli run-nysa-validation`. Rysunki i wykresy:
`pip install -e ".[films]"`, potem `python tools/films.py`.

```text
src/flood_decision/   hydrograph.py, priorities.py, storm.py, study.py, app.py, page.html: nowe
                      model/, sources/, cli.py i reszta: kod z hackathonu
data/                 deszcz, linie rzek, sieć opisana przez zespół (źródła: docs/DATA.md)
tests/                bilans wody, znane odpowiedzi, zapisane wyniki
tools/                obrazy z tej strony
results.json          wszystkie liczby
```

## Ograniczenia

- Jest tu jedna powódź, jedna rzeka i trzy miejsca. Niczego nie sprawdzałem na innej powodzi.
- Osiem odcinków ma razem 1810 km². Te powierzchnie wpisaliśmy na hackathonie i nie porównałem ich z urzędową powierzchnią
  zlewni. Ścinawka, Bystrzyca Dusznicka i Biała Głuchołaska nie są osobnymi odcinkami.
- Liczba ludzi, majątek, koszt, progi i wrażliwość to okrągłe szacunki wpisane na hackathonie. Nie porównałem ich
  z danymi urzędowymi. Projekt miał sprawdzić, czy model znajdzie zbiornik planowany w Kamieńcu, więc jego pierwsze
  miejsce nie jest niezależnym dowodem.
- Deszcz pochodzi z ERA5-Land, po jednym punkcie na odcinek. Program nie przetwarza żadnego zdjęcia satelitarnego.
  Wilgotność gleby ma dwa źródła.
- Model nie zna przerwanych tam, zalanych ulic, obsługi zbiorników ani prognoz.
- Miejsce, które wychodzi pierwsze, zasługuje na badanie przez hydrologów. Ranking nie mówi, czy zbiornik można i wolno tam zbudować.

## O projekcie

<div align="center">
<img src="docs/assets/event.webp" alt="Scena pierwszego dnia oraz dwóch z nas w słońcu po ostatnim dniu" width="840">

<img src="docs/assets/days.webp" alt="Wywiad z kapibarą zespołu i zespół przy stole" width="840">
</div>

Hackathon CASSINI „Space for Water”, Wrocław, 24-26 kwietnia 2026, wyzwanie „Disaster risk monitoring”, partnerem było
wrocławskie przedsiębiorstwo wodociągowe. [Strona miasta](https://www.wroclaw.pl/przedsiebiorczy-wroclaw/we-wroclawiu-ruszyl-cassini-hackathon-stworza-innowacyjne-rozwiazania-dla-przyszlosci)
cytuje moją wypowiedź, a [wydział](https://weii.pollub.pl/aktualnosci/cassini-hackathons-space-for-water-we-wroclawiu-884.html) o nas napisał.

**Zespół Irrigator:** Oleh Kropyva (lider), Ihor Paukov, Dmytro Verheles, Vladyslav Mytrofanov. Kod z hackathonu zapisał w gicie
Dmytro (`dtecx`), oryginał to [dtecx/retention-investment-prioritizer](https://github.com/dtecx/retention-investment-prioritizer).
Dmytro i ja dokończyliśmy projekt i przedstawiliśmy go jury. Moja część to mapa, dane, kod, prezentacja i film. Model godzinowy, próby z błędami, strona, testy i ten tekst są
moje, powstały w grudniu 2026.

**Historia.** Trzy commity z kwietnia 2026 zachowały autora i daty. Usunąłem z nich notatki robocze, dane przedsiębiorstwa
wodociągowego i inne pliki, których nie wolno dalej publikować, dlatego ich skróty różnią się od oryginału. Cała reszta ma
datę dnia, w którym powstała.

**Licencja.** Nowy kod: MIT. Kod z hackathonu należy do zespołu i jest tu za zgodą Dmytra, zob. [LICENSE](LICENSE). Dane
mają własne warunki, zob. [docs/DATA.md](docs/DATA.md): zawierają zmodyfikowane informacje Copernicus Climate Change Service i
Copernicus Emergency Management Service z 2024 roku. Źródłem pochodzenia danych wodowskazowych jest Instytut Meteorologii i
Gospodarki Wodnej, Państwowy Instytut Badawczy, dane te zostały przetworzone. Linie rzek © autorzy OpenStreetMap (ODbL).
Licencja nie obejmuje zdjęć i filmów: wywiad to zdjęcie CASSINI Hackathon Wrocław, pozostałe są zespołu.

Kontakt: `mail@kropyva.com`
