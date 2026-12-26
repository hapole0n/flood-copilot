# Data

| File | What | Source and terms |
|---|---|---|
| `data/raw/era5/<reach>/*.zip` | Hourly rain (and soil temperature or soil water) at one point per reach, September 2024 | ERA5-Land time series, Copernicus Climate Data Store. Contains modified Copernicus Climate Change Service information 2024 |
| `data/raw/cems_floods/data.grib` | Daily flow, runoff and root zone wetness of GloFAS | Copernicus Emergency Management Service, Early Warning Data Store. Contains modified CEMS information 2024 |
| `data/fixtures/copernicus_boris_scenario.json` | Rain sums and soil wetness per reach, made from the two files above by the team | as above |
| `data/fixtures/open_meteo_boris_scenario.json` | The same from the archive of Open-Meteo, used in an early test | Open-Meteo.com, CC BY 4.0 |
| `data/fixtures/imgw_peaks_2024_09.csv` | Highest daily flow at four gauges, 11 to 20 September 2024: one value per day, not the peak of an hour | Source of the data: Instytut Meteorologii i Gospodarki Wodnej, Państwowy Instytut Badawczy (IMGW-PIB). The data were processed |
| `data/fixtures/nysa_osm_river_geometry.geojson` | Lines of the Nysa Kłodzka and the Biała Lądecka | OpenStreetMap contributors, ODbL 1.0 |
| `data/fixtures/nysa_klodzka_network*.json` | Eight reaches, 1810 km² together: area, slope, curve number, threshold, people, assets, existing reservoirs | Round estimates entered by the team at the hackathon, not official values |
| other files in `data/fixtures/` | Small samples for the tests | the team |

Neither the European Commission nor ECMWF nor IMGW-PIB is responsible for what is made of these data here.

The gauge values were read by the team from the public archive of IMGW-PIB. Three of them stand in the data guide of the
hackathon (Bardo 846, Nysa 741, Skorogoszcz 864 m³/s). The fourth, Kłodzko 707 m³/s, was calculated back from the
threshold in the calibrated network, which the program of the team set to 72 % of the
measured value: 509.04 / 0.72 = 707. None of the four was compared with the archive again. How the archive forms its daily
value was not checked either, so `results.json` also has the best 24 hours in a row of the model. To check them:

```bash
python -m flood_decision.cli download-imgw-reference
python -m flood_decision.cli summarize-imgw-reference
```

`scripts/download_era5_land_soil.py` fetches the ERA5-Land files again, with an account of the Climate Data Store and
`pip install -e ".[download]"`.

What the repository of the team had and this one leaves out: measurements and samples of the water company, a map
database of the organisers, spreadsheets of the statistical office. They were given for the event or have no terms that
allow to publish them again. The jury dashboard needed them, so it is only in the history. No number of the README uses them.
