"""The numbers in the README and in results.json, and the page."""

import json
from pathlib import Path

import numpy as np
import pytest

from flood_decision.app import main
from flood_decision.film_data import film_data
from flood_decision.priorities import Errors, rank_places, robustness
from flood_decision.storm import load_nysa, load_storm
from flood_decision.study import hackathon_result, peaks_against_gauges, ranked

ROOT = Path(__file__).resolve().parents[1]
RESULTS = json.loads((ROOT / "results.json").read_text("utf-8"))


@pytest.fixture(scope="module")
def case():
    return load_nysa(), load_storm()


def test_the_result_of_the_hackathon_is_repeated():
    assert hackathon_result() == RESULTS["hackathon_model"]


@pytest.mark.parametrize("size", ["5", "10", "25", "50", "100"])
def test_ranking_is_the_stored_one(case, size):
    now = [(p.node_id, round(float(p.reduction_percent[0]), 1)) for p in ranked(*case, float(size))]
    stored = RESULTS["hourly_model"]["ranking_by_storage_mcm"][size]
    assert now == [(p["node_id"], pytest.approx(p["risk_reduction_percent"], abs=0.11)) for p in stored]


def test_the_old_model_gives_one_peak_for_every_size_of_storage(case):
    why = hackathon_result()["why"]
    assert [row["storage_mcm"] for row in why["by_storage"]] == [0.001, 1.0, 10.0, 50.0]
    assert {row["peak_after_m3s"] for row in why["by_storage"]} == {301.0}
    assert why["peak_is_cut_to_m3s"] * why["then_multiplied_by"] == pytest.approx(301, abs=1)
    # In the hourly model 1000 m3 change nothing that can be seen.
    network, storm = case
    small = next(p for p in rank_places(network, storm, sizes=(0.001,)) if p.node_id == "bardo_kamieniec_reach")
    assert small.peak_before[0] - small.peak_after[0] < 0.5


def test_percentages_of_all_places_have_the_same_base(case):
    places = rank_places(*case, sizes=(10.0, 50.0))
    assert len({float(p.risk_of_the_river[0]) for p in places}) == 1
    for p in places:
        assert p.reduction_percent[0] == pytest.approx(100 * p.points_removed[0] / p.risk_of_the_river[0])


def test_peaks_are_the_stored_ones(case):
    assert peaks_against_gauges(*case) == RESULTS["hourly_model"]["peaks_against_gauges"]


def test_no_place_makes_the_flood_worse(case):
    for place in rank_places(*case, sizes=(5.0, 50.0)):
        assert (place.risk_after <= place.risk_before + 1e-9).all()
        assert (place.peak_after <= place.peak_before + 1e-9).all()


def test_errors_of_zero_change_nothing(case):
    network, storm = case
    exact = rank_places(network, storm, sizes=(10.0,))
    drawn = rank_places(network, storm, sizes=(10.0,), errors=Errors.draw(0.0, 3, len(network.nodes), seed=1))
    for one, three in zip(exact, drawn, strict=True):
        np.testing.assert_allclose(three.score, one.score[0])


def test_shares_of_the_first_place_add_up_and_repeat(case):
    first = robustness(*case, 0.2, variants=60)
    assert sum(first.values()) == pytest.approx(1.0)
    assert first == robustness(*case, 0.2, variants=60)


def test_film_shows_the_same_numbers(case):
    data = film_data()
    assert max(data["before"]["bardo_kamieniec_reach"]) == 771
    assert data["ranking"]["10"] == RESULTS["hourly_model"]["ranking_by_storage_mcm"]["10"]
    assert data["first_share"]["10"]["bardo_kamieniec_reach"] == pytest.approx(
        RESULTS["trust"]["first_place_share"]["10"]["20"]["bardo_kamieniec_reach"], abs=0.002
    )


def test_page_is_complete_and_loads_nothing(tmp_path, capsys):
    page = tmp_path / "page.html"
    assert main(["report", "-o", str(page)]) == 0
    text = page.read_text("utf-8")
    assert "/*DATA*/null" not in text
    assert "not a warning system" in text
    assert "http://" not in text and "https://" not in text
    assert "Not a warning system" in capsys.readouterr().out


def test_wrong_size_is_refused():
    with pytest.raises(SystemExit):
        main(["rank", "--size", "0"])
