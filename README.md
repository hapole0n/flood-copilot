<div align="center">

**English** | [Polski](README.pl.md)

<img src="docs/assets/banner.webp" alt="Flood copilot: the river fills up hour by hour, the list of places changes its order with the size of the storage" width="840">

[![CI](https://github.com/hapole0n/flood-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/flood-copilot/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-000080?style=flat-square&logo=python&logoColor=white&labelColor=111111)
![Data: Copernicus](https://img.shields.io/badge/data-Copernicus-008080?style=flat-square&labelColor=111111)

</div>

There is money for one new flood reservoir on a river. Where should it be examined first? Flood copilot replays Storm Boris
(September 2024) on the Nysa Kłodzka hour by hour, puts new storage at each possible place and ranks the places by the
modelled risk that one million euro removes. With 10 million m³ the first place is **Kamieniec Ząbkowicki: 13 % less
modelled risk**. When every input is wrong by up to 20 %, it stays first in 73 of 100 trials.

> **This is a prototype from a hackathon and not a warning system.** It looks back at one flood with a simple model. In a
> flood follow IMGW, RCB and the emergency services.

<div align="center">
<img src="docs/assets/team.webp" alt="On the stage of the CASSINI Hackathon in Wrocław, confetti on the floor" width="840">
</div>

On the stage in Wrocław, April 2026. We were the team Irrigator at the CASSINI Hackathon "Space for Water" and took **5th
place of 21 teams**. The [demo film of the team](https://www.youtube.com/watch?v=VRYYEZ5DVx0) shows the version of the hackathon.

## The storm, hour by hour

<div align="center">
<img src="docs/assets/storm.webp" alt="Map of the river from 12 to 18 September 2024 and the flow at Kamieniec with and without 10 million m³ of storage" width="840">
</div>

The width of the river is the flow in the model, red means above the threshold of that reach. The strokes are the rain of
the hour. On the right, new storage at Kamieniec cuts the top of the wave and lets the water out afterwards. The map
does not show which land was flooded.

The same thing to click through is one HTML file that needs no internet: `flood-copilot report`, or `report.html` from the
[release](https://github.com/hapole0n/flood-copilot/releases/tag/v1.0.0).

## Results

New storage of 10 million m³, Storm Boris:

| Place | Less modelled risk downstream | Cost, rough | Risk points per million euro | Highest flow there, m³/s |
|---|---|---|---|---|
| **Kamieniec Ząbkowicki** | 13.1 % | 35 M€ | 0.45 | 771 to 583 |
| Biała Lądecka | 12.3 % | 56 M€ | 0.31 | 336 to 160 |
| Upper Nysa Kłodzka | 4.9 % | 55 M€ | 0.12 | 200 to 73 |

**The answer depends on the size.** With 5 or 10 million m³ Kamieniec is first. With 25 the Upper Nysa is ahead by a
little, with 50 the Biała Lądecka.

<div align="center">
<img src="docs/assets/trust.png" alt="Chart: how often each place is first when the inputs are wrong by up to 10 and 20 percent" width="760">
</div>

Each column is 1000 trials. Rain, threshold, people, assets, vulnerability and cost of every reach get their own random
error. At 25 million m³ the order is close to a coin toss between two places, and the program should say so.

What else moves the first place at 10 million m³:

- A fifth less runoff puts the Biała Lądecka first. A tenth less, or up to a fifth more, changes nothing.
- The speed of the flood wave, from 1 to 3 m/s, changes nothing.
- Kamieniec loses the first place when its people and assets are really below 47 % of what we entered.

### Does the river in the model look like the real one

<div align="center">
<img src="docs/assets/gauges.png" alt="Chart: flood peaks of the model and of four gauges" width="760">
</div>

The four peaks are 9 to 20 % too low, 15.6 % on average. No parameter of the hourly model was fitted to the gauges. The
model has no base flow, the water that was in the river before the rain, so it starts too low.

## Why 13 % and not 48 %

At the hackathon we showed 47.6 % for the same place, the same storm and the same storage. I ran that code again and it
gives exactly this number. The number is still wrong, and the reason is easy to miss.

Our model described a flood with its peak and its total volume. A reservoir took water out of the volume, and then the
peak was lowered by a formula. At Kamieniec 10 million m³ turned 846 m³/s into 301.

<div align="center">
<img src="docs/assets/two_models.png" alt="Chart: with 10 million m³ the old model lowers the peak to 301, the hourly model to 583 m³/s" width="760">
</div>

The hourly model counts the water. To let only 301 m³/s through, a reservoir at Kamieniec would have to hold 56 million
m³. With 10 million the best possible result is 583 m³/s, and only if the operator knows the whole flood in advance and
sets the outlet right from the start. So within this model 13 % is an upper limit too.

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
| 10 million m³ of storage lowered the peak from 846 to 301 m³/s | Water has a volume now, tests check that none appears or disappears |
| The model hit the four gauges because each reach had its own correction factor, from 0.1 to 2.95, set from the same flood | No correction factors, and the misses are shown |
| "96.5 % stability": the trials made all places wrong in the same direction, which hardly changes an order | Every reach gets its own error: 73 % at 20 % |
| The thresholds are 72 % of the peak measured in the same flood | Kept, but tried with the thresholds from before: Kamieniec is then first at 5, 10 and 25 million m³ |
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
pytest                           # 34 tests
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
- People, assets, cost, thresholds and areas of the reaches are round estimates that we entered at the hackathon. I did not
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
Dmytro and I finished the project and presented it to the jury. The hourly model, the trials, the page, the tests and this
text are mine and were written in December 2026.

**History.** The three commits of April 2026 keep their author and their dates. Working notes, data of the water company
and other files that may not be published again were taken out of them, so their hashes differ from the original.
Everything else carries the day on which it was written.

**Licence.** New code: MIT. The code of the hackathon belongs to the team and is published with the consent of Dmytro, see [LICENSE](LICENSE).
Data keep their own terms, see [docs/DATA.md](docs/DATA.md): contains modified Copernicus Climate Change Service and Copernicus
Emergency Management Service information 2024, data of IMGW-PIB (processed), river lines © OpenStreetMap contributors (ODbL).
Photos and films are not covered by the licence: Photo of the interview: CASSINI Hackathon Wrocław, all others: the team.

Contact: `mail@kropyva.com`
