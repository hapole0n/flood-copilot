"""Everything that the page and the films show: river lines, flows hour by hour, order of the places."""

from __future__ import annotations

import csv
import json
from typing import Any

from flood_decision.hydrograph import daily_means, local_inflow, route
from flood_decision.priorities import robustness
from flood_decision.storm import data_root, load_nysa, load_storm, observed_peaks
from flood_decision.study import place_row, ranked

SIZES = (5.0, 10.0, 25.0, 50.0)
SHORT = {
    "upper_nysa": "Upper Nysa",
    "biala_ladecka": "Biała Lądecka",
    "klodzko_reach": "Kłodzko",
    "bardo_kamieniec_reach": "Kamieniec Ząbkowicki",
    "topola_kozielno_reach": "Topola, Kozielno",
    "otmuchow_reach": "Otmuchów",
    "nysa_reach": "Nysa",
    "downstream_lewin_brzeg": "Lewin Brzeski",
}


def node_points() -> dict[str, tuple[float, float]]:
    """Longitude and latitude at which the team read the weather of each reach."""
    with (data_root() / "fixtures" / "nysa_node_coordinates.csv").open(encoding="utf-8") as file:
        return {row["node_id"]: (float(row["longitude"]), float(row["latitude"])) for row in csv.DictReader(file)}


def river_lines(every: int = 6) -> list[dict[str, Any]]:
    """River lines of OpenStreetMap, thinned, each point with the reach that is nearest to it on the same river."""
    points = node_points()
    main = {k: v for k, v in points.items() if k != "biala_ladecka"}
    shapes = json.loads((data_root() / "fixtures" / "nysa_osm_river_geometry.geojson").read_text("utf-8"))["features"]
    lines = []
    for shape in shapes:
        tributary = shape["properties"]["name"] != "Nysa Kłodzka"
        for way in shape["geometry"]["coordinates"]:
            kept = way[::every] if (len(way) - 1) % every == 0 else [*way[::every], way[-1]]
            middle = way[len(way) // 2]
            nearest = min(main, key=lambda k: ((main[k][0] - middle[0]) * 0.64) ** 2 + (main[k][1] - middle[1]) ** 2)
            lines.append(
                {
                    "node_id": "biala_ladecka" if tributary else nearest,
                    "points": [[round(x, 4), round(y, 4)] for x, y in kept],
                }
            )
    return lines


def film_data() -> dict[str, Any]:
    network, storm = load_nysa(), load_storm()
    local = local_inflow(network, storm.rain, storm.saturation)

    def hours(new_storage: dict[str, float]) -> dict[str, list[int]]:
        flows = route(network, local, new_storage=new_storage)
        return {node: [round(x) for x in flow.outflow.tolist()] for node, flow in flows.items()}

    ranking = {f"{size:g}": [place_row(place) for place in ranked(network, storm, size)] for size in SIZES}
    return {
        "start": storm.start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "names": SHORT,
        "points": node_points(),
        "lines": river_lines(),
        "threshold": {node.id: round(node.safe_peak_m3s) for node in network.nodes.values()},
        "observed": {node: peak for node, (_, peak) in observed_peaks().items()},
        "rain": {node: [round(x, 2) for x in rain.tolist()] for node, rain in storm.rain.items()},
        "before": hours({}),
        "before_day": {
            node: [round(x) for x in daily_means(flow.outflow).tolist()] for node, flow in route(network, local).items()
        },
        "after": {
            f"{size:g}": {p["node_id"]: hours({p["node_id"]: size}) for p in ranking[f"{size:g}"]} for size in SIZES
        },
        "ranking": ranking,
        "first_share": {f"{size:g}": robustness(network, storm, 0.2, size=size) for size in SIZES},
    }
