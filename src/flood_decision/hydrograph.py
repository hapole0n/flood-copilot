"""The storm hour by hour: rain, runoff, flood wave, reservoirs.

The model of the hackathon knew one number per river reach, the peak, and a new reservoir simply capped that peak. Here
water has a volume. What a reservoir holds back has to fit into it and comes out again later, so the balance closes and
small storage cannot stop a large flood.

All functions work on arrays whose last axis is time in steps of one hour. Every other axis is free, which lets the
uncertainty analysis run hundreds of variants at once.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np

from flood_decision.domain import RiverNetwork
from flood_decision.model.network import topological_order
from flood_decision.model.runoff import adjusted_curve_number, effective_base_curve_number, time_of_concentration_hours

SECONDS = 3600.0
MM_KM2_TO_M3 = 1000.0


@dataclass(frozen=True)
class RoutingParameters:
    """Numbers that hold for the whole river."""

    wave_speed_m_s: float = 2.0
    """Speed of the flood wave in the channel."""
    muskingum_x: float = 0.2
    """0: the reach stores like a lake, 0.5: the wave keeps its shape."""
    extra_hours: int = 96
    """Dry hours after the end of the rain record, so that the wave can leave the basin."""


@dataclass(frozen=True)
class NodeFlow:
    """Flow of one reach in m3/s and the water held back there in million m3."""

    local: np.ndarray
    inflow: np.ndarray
    outflow: np.ndarray
    stored_mcm: np.ndarray


def scs_excess_hourly(rain_mm: np.ndarray, curve_number: np.ndarray | float) -> np.ndarray:
    """Hourly runoff depth in mm from hourly rain, SCS curve number method applied to the running sum."""
    total = np.cumsum(rain_mm, axis=-1)
    retention = np.asarray(25400.0 / np.asarray(curve_number, float) - 254.0)[..., None]
    effective = np.maximum(total - 0.2 * retention, 0.0)
    runoff = effective**2 / (effective + retention)
    return np.diff(runoff, axis=-1, prepend=0.0)


def unit_hydrograph(concentration_hours: float) -> np.ndarray:
    """Triangular SCS unit hydrograph with hourly steps, sum 1."""
    peak = 0.5 + 0.6 * concentration_hours
    base = 2.67 * peak
    edges = np.arange(0.0, np.ceil(base) + 1.0)

    def cumulative(t: np.ndarray) -> np.ndarray:
        rising = t**2 / (base * peak)
        falling = 1.0 - np.maximum(base - t, 0.0) ** 2 / (base * (base - peak))
        return np.where(t <= peak, rising, falling)

    return np.diff(cumulative(edges))


def convolve(excess: np.ndarray, unit: np.ndarray) -> np.ndarray:
    """Runoff of every hour spread over the hours that follow, cut at the end of the record."""
    out = np.zeros_like(excess)
    for lag, weight in enumerate(unit):
        if lag >= excess.shape[-1]:
            break
        out[..., lag:] += weight * excess[..., : excess.shape[-1] - lag]
    return out


def muskingum(inflow: np.ndarray, length_km: float, parameters: RoutingParameters) -> np.ndarray:
    """Travel of a flood wave through a reach. The volume is kept; the peak arrives later and lower."""
    travel = length_km * 1000.0 / parameters.wave_speed_m_s / SECONDS
    # Short sections keep the scheme stable: the travel time of one section stays near one hour.
    sections = max(1, round(travel))
    k, x = travel / sections, parameters.muskingum_x
    if k < 1.0 / (2.0 * (1.0 - x)):
        return inflow.copy()
    x = min(x, 0.5 / k)
    bottom = 2.0 * k * (1.0 - x) + 1.0
    c0, c1, c2 = (1.0 - 2.0 * k * x) / bottom, (1.0 + 2.0 * k * x) / bottom, (2.0 * k * (1.0 - x) - 1.0) / bottom
    flow = inflow
    for _ in range(sections):
        out = np.empty_like(flow)
        out[..., 0] = flow[..., 0]
        for t in range(1, flow.shape[-1]):
            out[..., t] = c0 * flow[..., t] + c1 * flow[..., t - 1] + c2 * out[..., t - 1]
        flow = out
    return flow


def hold_back(
    inflow: np.ndarray, storage_mcm: np.ndarray | float, release_m3s: np.ndarray | float
) -> tuple[np.ndarray, np.ndarray]:
    """A reservoir that lets `release_m3s` through, keeps the rest until it is full and then spills.

    Returns outflow in m3/s and stored water in million m3. Inflow minus outflow is the change of the storage.
    """
    capacity = np.asarray(storage_mcm, float) * 1e6
    release = np.asarray(release_m3s, float)
    stored = np.zeros(np.broadcast_shapes(inflow.shape[:-1], capacity.shape, release.shape))
    out = np.empty((*stored.shape, inflow.shape[-1]))
    held = np.empty_like(out)
    for t in range(inflow.shape[-1]):
        water = stored + inflow[..., t] * SECONDS
        leaves = np.minimum(water, release * SECONDS)
        stored = water - leaves
        spill = np.maximum(stored - capacity, 0.0)
        stored = stored - spill
        out[..., t] = (leaves + spill) / SECONDS
        held[..., t] = stored / 1e6
    return out, held


def best_release(inflow: np.ndarray, storage_mcm: np.ndarray | float, steps: int = 40) -> np.ndarray:
    """Lowest constant release for which the water above it still fits into the storage.

    This is the best that any operator could do with one fixed setting, and it needs the whole flood to be known in
    advance. The result is therefore an upper limit of the effect of the storage.
    """
    capacity = np.asarray(storage_mcm, float) * 1e6
    shape = np.broadcast_shapes(inflow.shape[:-1], capacity.shape)
    low, high = np.zeros(shape), np.broadcast_to(inflow.max(axis=-1), shape).copy()
    for _ in range(steps):
        middle = (low + high) / 2.0
        above = np.maximum(inflow - middle[..., None], 0.0).sum(axis=-1) * SECONDS
        fits = above <= capacity
        high = np.where(fits, middle, high)
        low = np.where(fits, low, middle)
    return high


def daily_means(flow: np.ndarray) -> np.ndarray:
    """Mean of every full day of a record that begins at midnight. River archives give one value per day."""
    days = flow.shape[-1] // 24
    return flow[..., : 24 * days].reshape(*flow.shape[:-1], days, 24).mean(axis=-1)


def local_inflow(
    network: RiverNetwork, rain: Mapping[str, np.ndarray], saturation: Mapping[str, float], runoff_scale=1.0
) -> dict[str, np.ndarray]:
    """Runoff of the land beside every reach in m3/s. `runoff_scale` multiplies all volumes."""
    flows = {}
    for node_id, node in network.nodes.items():
        base = effective_base_curve_number(
            base_curve_number=node.base_curve_number,
            impervious_fraction=node.impervious_fraction,
            permeability_score=node.permeability_score,
            explicit_delta=node.curve_number_delta,
        )
        excess = scs_excess_hourly(np.asarray(rain[node_id], float), adjusted_curve_number(base, saturation[node_id]))
        unit = unit_hydrograph(time_of_concentration_hours(node.river_length_km, node.slope_m_per_km))
        scale = np.asarray(runoff_scale, float)[..., None] * node.area_km2 * MM_KM2_TO_M3 / SECONDS
        flows[node_id] = convolve(excess, unit) * scale
    return flows


def route(
    network: RiverNetwork,
    local: Mapping[str, np.ndarray],
    *,
    new_storage: Mapping[str, np.ndarray | float] | None = None,
    parameters: RoutingParameters | None = None,
    upstream: Mapping[str, NodeFlow] | None = None,
) -> dict[str, NodeFlow]:
    """Carries the flood from the springs to the mouth.

    `new_storage` gives million m3 of additional storage per reach, operated with `best_release`. `upstream` holds
    results that a change further down cannot touch; they are taken over instead of being calculated again.
    """
    parameters = parameters or RoutingParameters()
    new_storage = new_storage or {}
    existing = network.reservoirs_by_node()
    flows: dict[str, NodeFlow] = dict(upstream or {})
    for node_id in topological_order(network):
        if node_id in flows:
            continue
        node = network.nodes[node_id]
        inflow = np.asarray(local[node_id], float)
        for item in node.upstream_ids:
            inflow = inflow + muskingum(flows[item].outflow, node.river_length_km, parameters)
        outflow, stored = inflow, np.zeros_like(inflow)
        reservoirs = existing.get(node_id, [])
        if reservoirs:
            capacity = sum(item.available_storage_mcm for item in reservoirs)
            release = sum(item.max_release_m3s for item in reservoirs if item.max_release_m3s is not None)
            outflow, stored = hold_back(outflow, capacity, release or np.inf)
        if node_id in new_storage:
            size = new_storage[node_id]
            outflow, held = hold_back(outflow, size, best_release(outflow, size))
            stored = stored + held
        flows[node_id] = NodeFlow(np.asarray(local[node_id], float), inflow, outflow, stored)
    return flows
