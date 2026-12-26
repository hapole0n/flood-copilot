"""Rain and river records of Storm Boris, September 2024, as they lie in `data/`."""

from __future__ import annotations

import csv
import io
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np

from flood_decision.data_io import load_rainfall_scenario, load_river_network
from flood_decision.domain import RiverNetwork

RAIN_HOURS = 144


@dataclass(frozen=True)
class Storm:
    """One storm: hourly rain per reach in mm, soil wetness before it, first hour."""

    start: datetime
    rain: dict[str, np.ndarray]
    saturation: dict[str, float]

    @property
    def hours(self) -> int:
        return len(next(iter(self.rain.values())))

    def time(self, hour: int) -> datetime:
        return self.start + timedelta(hours=int(hour))


def data_root() -> Path:
    """`data/` of the repository. The package is meant to be installed with `pip install -e .`."""
    root = Path(__file__).resolve().parents[2] / "data"
    if not (root / "fixtures").is_dir():
        raise FileNotFoundError("data/fixtures not found: install from a clone with `pip install -e .`")
    return root


def read_era5_rain(archive: Path) -> tuple[datetime, np.ndarray]:
    """First hour and hourly precipitation in mm from one archive of the Copernicus Climate Data Store."""
    with zipfile.ZipFile(archive) as packed:
        name = next(item for item in packed.namelist() if "precipitation" in item)
        rows = list(csv.DictReader(io.TextIOWrapper(packed.open(name), "utf-8")))[:RAIN_HOURS]
    start = datetime.fromisoformat(rows[0]["valid_time"]).replace(tzinfo=UTC)
    return start, np.clip([float(row["tp"]) * 1000.0 for row in rows], 0.0, None)


def load_storm(dry_hours: int = 96, root: Path | None = None) -> Storm:
    """ERA5-Land rain of 11 to 16 September 2024, followed by dry hours in which the wave runs out."""
    root = root or data_root()
    rain, starts = {}, set()
    for archive in sorted((root / "raw" / "era5").glob("*/*.zip")):
        start, record = read_era5_rain(archive)
        starts.add(start)
        rain[archive.parent.name] = np.concatenate([record, np.zeros(dry_hours)])
    if len(starts) != 1:
        raise ValueError(f"rain records do not begin at the same hour: {sorted(starts)}")
    scenario = load_rainfall_scenario(root / "fixtures" / "copernicus_boris_scenario.json")
    return Storm(starts.pop(), rain, {node: scenario.soil_saturation_for(node) for node in rain})


def load_nysa(root: Path | None = None, *, calibrated: bool = True) -> RiverNetwork:
    """The eight reaches of the Nysa Klodzka as the team described them at the hackathon."""
    name = "nysa_klodzka_network_calibrated.json" if calibrated else "nysa_klodzka_network.json"
    return load_river_network((root or data_root()) / "fixtures" / name)


def observed_peaks(root: Path | None = None) -> dict[str, tuple[str, float]]:
    """Highest daily flow at the gauges, 11 to 20 September 2024: reach, gauge, m3/s. Source: IMGW-PIB.

    One value per day, not the peak of an hour. Klodzko: calculated back from a threshold of the team, see docs/DATA.md.
    """
    with ((root or data_root()) / "fixtures" / "imgw_peaks_2024_09.csv").open(encoding="utf-8") as file:
        return {row["node_id"]: (row["station"], float(row["peak_m3s"])) for row in csv.DictReader(file)}
