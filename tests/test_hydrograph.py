"""Water balance and known answers of the hourly model."""

import numpy as np
import pytest

from flood_decision.hydrograph import (
    SECONDS,
    RoutingParameters,
    best_release,
    daily_means,
    hold_back,
    local_inflow,
    muskingum,
    route,
    scs_excess_hourly,
    unit_hydrograph,
)
from flood_decision.model.runoff import scs_runoff_mm
from flood_decision.storm import load_nysa, load_storm, observed_peaks


@pytest.fixture(scope="module")
def river():
    network, storm = load_nysa(), load_storm()
    return network, storm, local_inflow(network, storm.rain, storm.saturation)


def wave(hours: int = 200) -> np.ndarray:
    flow = 500.0 * np.exp(-(((np.arange(hours) - 40) / 12.0) ** 2))
    return np.where(flow > 0.1, flow, 0.0)


def test_hourly_runoff_adds_up_to_the_formula_for_the_whole_storm():
    rain = np.random.default_rng(1).uniform(0, 6, 60)
    assert scs_excess_hourly(rain, 75.0).sum() == pytest.approx(scs_runoff_mm(rain.sum(), 75.0))


def test_runoff_of_a_textbook_storm():
    # CN 80: retention 63.5 mm, 100 mm of rain give (100 - 12.7)^2 / (100 + 50.8) = 50.5 mm.
    assert scs_excess_hourly(np.array([100.0]), 80.0).sum() == pytest.approx(50.54, abs=0.01)


@pytest.mark.parametrize("hours", [1.0, 4.5, 20.0])
def test_unit_hydrograph_keeps_the_volume(hours):
    unit = unit_hydrograph(hours)
    assert unit.sum() == pytest.approx(1.0)
    assert (unit >= 0).all()


def test_a_reach_keeps_the_volume_and_delays_and_lowers_the_peak():
    inflow = wave()
    outflow = muskingum(inflow, 54.0, RoutingParameters())
    assert outflow.sum() == pytest.approx(inflow.sum(), rel=1e-6)
    assert outflow.max() < inflow.max()
    # 54 km at 2 m/s are 7.5 hours.
    assert outflow.argmax() - inflow.argmax() in (7, 8)


def test_reservoir_loses_no_water_and_never_holds_more_than_its_size():
    inflow = wave()
    outflow, stored = hold_back(inflow, 5.0, 200.0)
    assert (inflow - outflow).sum() * SECONDS / 1e6 == pytest.approx(stored[-1], abs=1e-9)
    assert stored.max() == pytest.approx(5.0)
    assert (stored >= 0).all()


def test_best_release_uses_exactly_the_storage_there_is():
    inflow = wave()
    release = best_release(inflow, 10.0)
    outflow, stored = hold_back(inflow, 10.0, release)
    assert stored.max() == pytest.approx(10.0, rel=1e-3)
    assert outflow.max() == pytest.approx(release, rel=1e-3)
    # A little less water let through does not fit any more, the reservoir spills.
    assert hold_back(inflow, 10.0, 0.95 * release)[0].max() > release


def test_storage_above_the_volume_of_the_wave_holds_everything():
    inflow = wave()
    assert best_release(inflow, 1.01 * inflow.sum() * SECONDS / 1e6) == pytest.approx(0.0, abs=1e-6)


def test_the_river_loses_no_water(river):
    network, _, local = river
    flows = route(network, local, new_storage={"bardo_kamieniec_reach": 10.0})
    came = sum(flow.sum() for flow in local.values())
    left = flows["downstream_lewin_brzeg"].outflow.sum()
    # What has not left the basin at the end of the record is a rest in the channels.
    assert left == pytest.approx(came, rel=0.01)
    assert left <= came * (1 + 1e-9)


def test_daily_means_of_a_known_record():
    np.testing.assert_allclose(daily_means(np.arange(50.0)), [11.5, 35.5])


def test_highest_day_is_a_fifth_to_two_fifths_below_the_gauges(river):
    """The error that the README states. The gauges have one value per day, so days are compared with days."""
    network, storm, local = river
    assert storm.start.hour == 0
    flows = route(network, local)
    for node_id, (station, observed) in observed_peaks().items():
        assert 0.6 < daily_means(flows[node_id].outflow).max() / observed < 0.8, station


def test_variants_at_once_give_the_same_as_one_by_one(river):
    network, storm, local = river
    rain = {node: np.stack([r, 1.2 * r]) for node, r in storm.rain.items()}
    both = route(network, local_inflow(network, rain, storm.saturation))
    single = route(network, local)
    for node_id in network.nodes:
        np.testing.assert_allclose(both[node_id].outflow[0], single[node_id].outflow)
