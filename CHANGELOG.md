# Changelog

## 1.0.0, 26 December 2026

- Hourly model of the storm: rain, runoff, flood wave, reservoirs with a volume.
- Ranking of places for new storage on top of it, for 5 to 100 million m³.
- Comparison of daily flows with four gauges: the model is 23 to 36 % too low.
- The reason for the 47.6 % of the hackathon: the peak was cut to a fixed flow whatever the size of the reservoir.
- 1000 trials with wrong inputs, and the point at which the first place changes.
- `flood-copilot rank`, `gauges`, `results`, `report`. `results.json` holds every number of the README.
- A page with map, flood wave and ranking that works without the internet.
- Tests for the water balance and for every stored result, CI.
- Removed: jury dashboard, reader of the statistical spreadsheets, Sentinel-1 scripts that were never used in the ranking,
  data without terms for publishing.

## 0.1.0, April 2026

- Code of the hackathon by the team Irrigator, commits by dtecx.
