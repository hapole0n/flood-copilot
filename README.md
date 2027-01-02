<div align="center">

**English** | [Polski](README.pl.md)

<img src="docs/assets/banner.webp" alt="Flood copilot: the river fills up hour by hour, the list of places changes its order with the size of the storage" width="840">

[![CI](https://github.com/hapole0n/flood-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/flood-copilot/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-000080?style=flat-square&logo=python&logoColor=white&labelColor=111111)
![Data: Copernicus](https://img.shields.io/badge/data-Copernicus-008080?style=flat-square&labelColor=111111)

</div>

There is money for one new flood reservoir on a river. Where should it be examined first? Flood copilot replays Storm Boris
(September 2024) on the Nysa Kłodzka hour by hour, puts new storage at each possible place and ranks the places by the
modelled risk that one million euro removes. With 10 million m³ the first place is **Kamieniec Ząbkowicki: 11 % less
modelled risk on the whole river**. When six inputs (rain, threshold, people, assets,
vulnerability, cost) are each wrong by up to 20 %, it stays first in 73 of 100 trials.

The model carries too little water: its highest daily flow is **23 to 36 % lower than at the four gauges** on the river.

> **This is a prototype from a hackathon and not a warning system.** It looks back at one flood with a simple model. In a
> flood follow IMGW, RCB and the emergency services.

<div align="center">
<img src="docs/assets/team.webp" alt="Seven people on the stage of the CASSINI Hackathon in Wrocław: Dmytro and I in yellow shirts with organisers of the event" width="840">
</div>

Dmytro and I (yellow shirts) with organisers of the event in Wrocław, April 2026. Our team Irrigator (Oleh Kropyva, Ihor Paukov,
Dmytro Verheles, Vladyslav Mytrofanov) took **5th place of 21 teams** at the CASSINI Hackathon "Space for Water". The [demo film of the team](https://www.youtube.com/watch?v=VRYYEZ5DVx0) shows the version of the hackathon.

## The storm, hour by hour

<div align="center">
<img src="docs/assets/storm.webp" alt="Map of the river from 12 to 18 September 2024 and the flow at Kamieniec with and without 10 million m³ of storage" width="840">
</div>

The width of the river is the flow in the model, red means above the threshold of that reach. The strokes are the rain of
the hour. On the right, new storage at Kamieniec cuts the top of the wave and lets the water out afterwards. The map
does not show which land was flooded.

The same thing to click through is one HTML file that needs no internet: `flood-copilot report`, or `report.html` from the
[release](https://github.com/hapole0n/flood-copilot/releases/tag/v1.0.0).

### Does the river in the model look like the real one

<div align="center">
<img src="docs/assets/gauges.png" alt="Chart: highest daily flow in the model and at four gauges, the model is 23 to 36 percent lower" width="760">
</div>

Only roughly. The archive of the gauges has one value per day, so I compare it with the mean of a day in the model. All four
are too low: Skorogoszcz by 23 %, Nysa by 25 %, Bardo by 27 %, Kłodzko by 36 %. With the best 24 hours in a row instead of a
calendar day it is still 21 to 31 %. The real peak of the hour was higher than the daily value and is not in the data.

The 707 m³/s of Kłodzko was not read from the archive. I calculated it back from the threshold that our program had set to
72 % of the measured value. No parameter of the hourly model was fitted to the gauges. One known gap is the base flow, the
water that was in the river before the rain. It can explain only a part of the difference, I do not know the rest.

## Results

New storage of 10 million m³, Storm Boris:

| Place | Risk points removed | Share of the risk of the whole river | Cost, rough | Points per million euro | Highest flow there, m³/s |
|---|---|---|---|---|---|
| **Kamieniec Ząbkowicki** | 15.6 | 11.0 % | 35 M€ | 0.45 | 771 to 583 |
| Biała Lądecka | 17.3 | 12.2 % | 56 M€ | 0.31 | 336 to 160 |
| Upper Nysa Kłodzka | 6.6 | 4.6 % | 55 M€ | 0.12 | 200 to 73 |

The Biała Lądecka removes more risk. Kamieniec is first only because it is cheaper, and both costs are rough estimates.
Every percentage of risk on this page is a share of the same sum, the risk of all eight reaches without new storage.

**The answer depends on the size.** With 5 or 10 million m³ Kamieniec is first. With 25 the Upper Nysa is ahead by a
little, with 50 the Biała Lądecka.

<div align="center">
<img src="docs/assets/trust.png" alt="Chart: how often each place is first when the inputs are wrong by up to 10 and 20 percent" width="760">
</div>

Each column is 1000 trials. Rain, threshold, people, assets, vulnerability and cost of every reach get their own random
error. At 25 million m³ the order is close to a coin toss between two places, and the program should say so.

What else moves the first place at 10 million m³:

- A fifth less runoff puts the Biała Lądecka first, a tenth less changes nothing. The model misses the gauges by more than a
  fifth, but in the other direction: it needs more water. With 10 to 80 % more runoff Kamieniec stays first.
- The speed of the flood wave, from 1 to 3 m/s, changes nothing.
- Kamieniec loses the first place when its people and assets are really below 47 % of what we entered.

## Why 11 % and not 39 %

At the hackathon we showed 47.6 % for the same place, the same storm and the same storage. That was the share of the risk
from Kamieniec downwards. Counted over the whole river it is 38.5 %. I ran the code again and it gives exactly these
numbers. They are wrong, because **the size of the reservoir did not matter for the peak**.

As soon as there was any new storage at Kamieniec, the code cut the peak to a fixed flow of 548 m³/s, 90 % of the threshold.
It never checked whether the water above that fits into the reservoir. Then it multiplied the result by the correction
factor of the reach, 0.549, and got 301 m³/s. A reservoir of 1000 m³ lowered the flood of 846 m³/s to the same 301 as one of
10 or 50 million m³. The model also had a formula that looks at the volume. Alone it would have given 792 m³/s.

<div align="center">
<img src="docs/assets/two_models.png" alt="Chart: in the old model 1000 m³ and 10 million m³ both lower the peak from 846 to 301 m³/s. In the hourly model 1000 m³ change nothing and 10 million m³ lower it from 771 to 583" width="760">
</div>

The hourly model counts the water. To let only 301 m³/s through, a reservoir at Kamieniec would have to hold 56 million
m³. With 10 million the best possible result is 583 m³/s, and only if the operator knows the whole flood in advance and
sets the outlet right from the start. So within this model 11 % is an upper limit too.

```mermaid
flowchart LR
    rain["ERA5-Land<br/>rain of every hour"] --> runoff["Runoff<br/>SCS curve number"]
    wet["Wet soil<br/>GloFAS, ERA5-Land"] --> runoff
    runoff --> unit["Unit hydrograph<br/>how fast it reaches the river"]
    unit --> route["Muskingum routing<br/>8 reaches, 4 existing reservoirs"]
    new["New storage<br/>3 places, 5 to 100 million m³"] --> route
    route --> risk["Risk points<br/>flow, volume, people, assets"]
    risk --> rank["Ranking<br/>points per million euro"]
    errors["1000 trials<br/>with wrong inputs"] --> rank
```

The outlet of the new reservoir is found by bisection: the lowest constant flow for which the water above it still fits
into the storage ([hydrograph.py](src/flood_decision/hydrograph.py)). All variants run at once as NumPy arrays, so a
thousand trials for one size take seconds.

## What went wrong and what I changed

| What was wrong | What I did |
|---|---|
| The peak was cut to a fixed flow whatever the size of the reservoir: 1000 m³ lowered 846 m³/s to 301, the same as 10 million m³ | What is held back has to fit into the storage. Tests check that no water appears or disappears |
| My first comparison with the gauges set the peak of one hour in the model against a value per day and gave 9 to 20 % too low | Days against days: 23 to 36 % too low |
| My first percentages had a different base for every place, the risk downstream of it | One base, the whole river, and the points beside it |
| The model hit the four gauges because each reach had its own correction factor, from 0.1 to 2.95, set from the same flood | No correction factors, and the misses are shown |
| "96.5 % stability": the trials made all places wrong in the same direction, which hardly changes an order | Every reach gets its own error: 73 % at 20 % |
| The thresholds at the four gauges are 72 % of the highest daily flow of the same flood. The vulnerability of six of the eight reaches was adjusted to that flood too, for Lewin Brzeski from 1.20 to 1.54 | Kept, but tried with both from before: Kamieniec is then first at 5, 10 and 25 million m³ |
| "153,500 protected people" are all people in the model downstream, also those for whom nothing changes | Counted are only reaches that fall below their threshold |
| 62,000 people at Kamieniec include a benefit for towns further down, and these towns are counted again in their own reaches | Not corrected, there is no better number. The 47 % above shows how much it matters |
| Seven of the eight weather files hold soil temperature where we wanted soil water. Their wetness comes from GloFAS, that of the Upper Nysa from ERA5-Land | Not corrected, listed under limitations |

## Run it

```bash
git clone https://github.com/hapole0n/flood-copilot
cd flood-copilot
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

flood-copilot rank --size 10     # the table above
flood-copilot gauges             # model and gauges
flood-copilot report             # outputs/report.html
flood-copilot results            # every number of this page, results.json, about a minute
pytest                           # 37 tests
```

The ranking of the hackathon, unchanged: `python -m flood_decision.cli run-nysa-validation`. The drawings and charts:
`pip install -e ".[films]"`, then `python tools/films.py`.

```text
src/flood_decision/   hydrograph.py, priorities.py, storm.py, study.py, app.py, page.html: new
                      model/, sources/, cli.py and the rest: code of the hackathon
data/                 rain, river lines, the network of the team (sources: docs/DATA.md)
tests/                water balance, known answers, stored results
tools/                pictures of this page
results.json          all numbers
```

## Limitations

- One storm, one river, three places. Nothing here was tested on another flood.
- The eight reaches add up to 1810 km². We entered these areas at the hackathon and I did not compare them with the official
  area of the basin. The Ścinawka, the Bystrzyca Dusznicka and the Biała Głuchołaska are no reaches of their own.
- People, assets, cost, thresholds and vulnerability are round estimates that we entered at the hackathon. I did not
  check them against official data. The project was built to see whether a model finds the reservoir that is planned at
  Kamieniec, so its first place is no independent proof.
- The rain comes from ERA5-Land, one point per reach. No satellite image is processed. The soil wetness has two sources.
- The model has no broken dams, no flooded streets, no operators and no forecast.
- A place that comes first deserves a study by hydrologists. The ranking says nothing about whether a reservoir can or may be built there.

## About

<div align="center">
<img src="docs/assets/event.webp" alt="The stage on the first day, and two of us in the sun after the last day" width="840">

<img src="docs/assets/days.webp" alt="Interview with the capybara of the team, and the team at its table" width="840">
</div>

CASSINI Hackathon "Space for Water", Wrocław, 24 to 26 April 2026, challenge "Disaster risk monitoring", with the water
company of Wrocław as partner. The [page of the city](https://www.wroclaw.pl/przedsiebiorczy-wroclaw/we-wroclawiu-ruszyl-cassini-hackathon-stworza-innowacyjne-rozwiazania-dla-przyszlosci)
quotes me, the [faculty](https://weii.pollub.pl/aktualnosci/cassini-hackathons-space-for-water-we-wroclawiu-884.html) wrote about us.

**Team Irrigator:** Oleh Kropyva (leader), Ihor Paukov, Dmytro Verheles, Vladyslav Mytrofanov. The code of the hackathon was
committed by Dmytro (`dtecx`), the original is [dtecx/retention-investment-prioritizer](https://github.com/dtecx/retention-investment-prioritizer).
Dmytro and I finished the project and presented it to the jury. My part was the map, the data, code, the slides and the film. The hourly model, the trials, the page, the tests and this
text are mine and were written in December 2026.

**History.** The three commits of April 2026 keep their author and their dates. Working notes, data of the water company
and other files that may not be published again were taken out of them, so their hashes differ from the original.
Everything else carries the day on which it was written.

**Licence.** New code: MIT. The code of the hackathon belongs to the team and is published with the consent of Dmytro, see [LICENSE](LICENSE).
Data keep their own terms, see [docs/DATA.md](docs/DATA.md): contains modified Copernicus Climate Change Service and Copernicus
Emergency Management Service information 2024, data of IMGW-PIB (processed), river lines © OpenStreetMap contributors (ODbL).
Photos and films are not covered by the licence: Photo of the interview: CASSINI Hackathon Wrocław, all others: the team.

Contact: `mail@kropyva.com`
