"""Every number of the README: the ranking of the hackathon, the hourly model, and how far both can be trusted."""

from __future__ import annotations

import tempfile
from typing import Any

import numpy as np

from flood_decision.data_io import load_rainfall_scenario
from flood_decision.domain import RiverNetwork, VirtualRetention
from flood_decision.hydrograph import SECONDS, RoutingParameters, best_release, daily_means, local_inflow, route
from flood_decision.model.network import run_network, total_risk
from flood_decision.model.ranking import RetentionPolicy, best_result_per_node, rank_retention_candidates
from flood_decision.priorities import Place, break_even, model_area_km2, rank_places, robustness
from flood_decision.storm import Storm, data_root, load_nysa, load_storm, observed_peaks
from flood_decision.uncertainty import analyze_ranking_uncertainty

HACKATHON_SIZES = [10.0, 25.0, 50.0, 100.0]
KAMIENIEC = "bardo_kamieniec_reach"
CUBIC_METRES_1000 = 0.001
"""A storage of 1000 m3, in million m3."""


def _r(value: Any, digits: int = 2) -> float:
    return round(float(np.asarray(value).reshape(-1)[0]), digits)


def hackathon_result() -> dict[str, Any]:
    """The ranking as it was shown on 26 April 2026, calculated again with the unchanged model of the team."""
    fixtures = data_root() / "fixtures"
    network = load_nysa()
    scenario = load_rainfall_scenario(fixtures / "copernicus_boris_scenario.json")
    best = best_result_per_node(rank_retention_candidates(network, scenario, storage_options_mcm=HACKATHON_SIZES))
    with tempfile.TemporaryDirectory() as folder:
        shares, _ = analyze_ranking_uncertainty(
            network_path=fixtures / "nysa_klodzka_network_calibrated.json",
            scenario_path=fixtures / "copernicus_boris_scenario.json",
            output_dir=folder,
            storage_options=HACKATHON_SIZES,
        )
    top = best[0]
    limit = network.nodes[top.node_id].safe_peak_m3s * RetentionPolicy.from_network(network).max_release_fraction
    before = run_network(network, scenario)

    def with_storage(size: float, release: float | None) -> tuple[float, float]:
        """Peak at the place in m3/s and the share of the risk of the whole river that is gone, in percent."""
        after = run_network(network, scenario, virtual_retention=VirtualRetention(top.node_id, size, release))
        return after[top.node_id].outflow_peak_m3s, 100 * (1 - total_risk(after) / total_risk(before))

    peak_after, whole_river = with_storage(top.storage_mcm, limit)
    return {
        "first": top.node_id,
        "storage_mcm": top.storage_mcm,
        "risk_reduction_percent_as_shown_from_the_place_down": _r(100 * top.risk_reduction / top.baseline_risk, 1),
        "risk_reduction_percent": _r(whole_river, 1),
        "settlements": top.protected_settlement_count,
        "people_downstream": int(top.protected_population),
        "effect_per_cost": _r(top.benefit_cost_ratio),
        "first_share_with_common_errors": _r(shares.iloc[0]["top_candidate_share"], 3),
        "peak_before_m3s": _r(before[top.node_id].outflow_peak_m3s, 0),
        "peak_after_m3s": _r(peak_after, 0),
        "why": {
            "peak_is_cut_to_m3s": _r(limit, 0),
            "then_multiplied_by": _r(network.nodes[top.node_id].peak_calibration_factor, 3),
            "peak_from_its_volume_formula_alone_m3s": _r(with_storage(top.storage_mcm, None)[0], 0),
            "by_storage": [
                {"storage_mcm": size, "peak_after_m3s": _r(peak, 0), "risk_reduction_percent": _r(share, 1)}
                for size in (CUBIC_METRES_1000, 1.0, 10.0, 50.0)
                for peak, share in [with_storage(size, limit)]
            ],
        },
        "peak_correction_factors": {n.id: _r(n.peak_calibration_factor) for n in network.nodes.values()},
    }


def place_row(place: Place) -> dict[str, Any]:
    return {
        "node_id": place.node_id,
        "storage_mcm": place.storage_mcm,
        "cost_m_eur": _r(place.cost_m_eur, 1),
        "risk_points_removed": _r(place.points_removed, 1),
        "risk_reduction_percent": _r(place.reduction_percent, 1),
        "risk_points_per_m_eur": _r(place.score, 3),
        "peak_before_m3s": _r(place.peak_before, 0),
        "peak_after_m3s": _r(place.peak_after, 0),
        "people_below_threshold": int(place.people_relieved[0]),
    }


def ranked(network: RiverNetwork, storm: Storm, size: float, **options: Any) -> list[Place]:
    """Places with the same storage size, best first."""
    return sorted(rank_places(network, storm, sizes=(size,), **options), key=lambda p: -float(p.score[0]))


def peaks_against_gauges(network: RiverNetwork, storm: Storm) -> list[dict[str, Any]]:
    """Highest daily flow of the hourly model beside the highest daily flow at the gauge.

    The archive of the gauges has one value per day, so the model is averaged over calendar days (UTC). The best 24
    hours in a row show what another beginning of the day could change. Nothing in the hourly model was fitted.
    """
    flows = route(network, local_inflow(network, storm.rain, storm.saturation))
    rows = []
    for node_id, (station, observed) in observed_peaks().items():
        flow = flows[node_id].outflow
        days = daily_means(flow)
        any_24_hours = np.convolve(flow, np.ones(24) / 24, mode="valid").max()
        rows.append(
            {
                "node_id": node_id,
                "station": station,
                "observed_day_m3s": observed,
                "model_day_m3s": _r(days.max(), 0),
                "difference_percent": _r(100 * (days.max() / observed - 1), 1),
                "model_day_utc": storm.time(24 * days.argmax()).strftime("%Y-%m-%d"),
                "difference_percent_best_24_hours": _r(100 * (any_24_hours / observed - 1), 1),
                "model_highest_hour_m3s": _r(flow.max(), 0),
                "model_highest_hour_utc": storm.time(flow.argmax()).strftime("%Y-%m-%d %H:%M"),
            }
        )
    return rows


def storage_for_target(network: RiverNetwork, storm: Storm, node_id: str, target_m3s: float) -> float:
    """Million m3 that have to be held back at a reach so that no more than `target_m3s` flows on."""
    flow = route(network, local_inflow(network, storm.rain, storm.saturation))[node_id].outflow
    return float(np.maximum(flow - target_m3s, 0).sum() * SECONDS / 1e6)


def run_study(variants: int = 1000) -> dict[str, Any]:
    """Calculates everything again. About two minutes with 1000 variants."""
    network, storm = load_nysa(), load_storm()
    hackathon = hackathon_result()
    policy = RetentionPolicy.from_network(network)
    limit = network.nodes[KAMIENIEC].safe_peak_m3s * policy.max_release_fraction
    flow = route(network, local_inflow(network, storm.rain, storm.saturation))[KAMIENIEC].outflow
    gauges = peaks_against_gauges(network, storm)
    ranking = {f"{size:g}": [place_row(p) for p in ranked(network, storm, size)] for size in (5.0, *HACKATHON_SIZES)}
    return {
        "event": "Storm Boris, Nysa Klodzka, 11 to 16 September 2024",
        "base_of_risk_reduction_percent": "modelled risk of all eight reaches without new storage",
        "hackathon_model": hackathon,
        "hourly_model": {
            "peaks_against_gauges": gauges,
            "mean_absolute_difference_percent": _r(np.mean([abs(g["difference_percent"]) for g in gauges]), 1),
            "ranking_by_storage_mcm": ranking,
            "kamieniec": {
                "limit_of_the_hackathon_model_m3s": _r(limit, 0),
                "storage_needed_for_that_limit_mcm": _r(storage_for_target(network, storm, KAMIENIEC, limit), 1),
                "storage_needed_for_the_peak_it_showed_mcm": _r(
                    storage_for_target(network, storm, KAMIENIEC, hackathon["peak_after_m3s"]), 1
                ),
                "lowest_peak_with_10_mcm_m3s": _r(best_release(flow, 10.0), 0),
                "lowest_peak_with_1000_m3_m3s": _r(best_release(flow, CUBIC_METRES_1000), 0),
                "volume_of_the_wave_mcm": _r(flow.sum() * SECONDS / 1e6, 0),
            },
        },
        "trust": {
            "variants": variants,
            "first_place_share": {
                f"{size:g}": {
                    f"{100 * wrong:.0f}": {
                        k: _r(v, 3) for k, v in robustness(network, storm, wrong, variants=variants, size=size).items()
                    }
                    for wrong in (0.1, 0.2)
                }
                for size in (5.0, 10.0, 25.0, 50.0)
            },
            "kamieniec_stays_first_down_to_this_share_of_its_people_and_assets": _r(
                break_even(network, storm, KAMIENIEC)
            ),
            "first_with_thresholds_and_vulnerability_from_before_the_calibration": {
                f"{size:g}": ranked(load_nysa(calibrated=False), storm, size)[0].node_id
                for size in (5.0, 10.0, 25.0, 50.0)
            },
            "first_with_runoff_volume": {
                str(scale): ranked(network, storm, 10.0, runoff_scale=scale)[0].node_id
                for scale in (0.8, 0.9, 1.0, 1.1, 1.2, 1.4, 1.6, 1.8)
            },
            "first_with_wave_speed_m_s": {
                str(speed): ranked(network, storm, 10.0, parameters=RoutingParameters(wave_speed_m_s=speed))[0].node_id
                for speed in (1.0, 1.5, 2.0, 2.5, 3.0)
            },
        },
        "area_of_the_model_km2": _r(model_area_km2(network, "downstream_lewin_brzeg"), 0),
    }
