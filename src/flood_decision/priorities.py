"""Ranking of places for new storage with the hourly model, and what happens to it when the inputs are wrong."""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from flood_decision.domain import RiverNetwork
from flood_decision.hydrograph import SECONDS, NodeFlow, RoutingParameters, local_inflow, route
from flood_decision.model.network import downstream_closure, upstream_closure
from flood_decision.model.ranking import RetentionPolicy, estimate_retention_cost_m_eur
from flood_decision.storm import Storm

SIZES_MCM = (5.0, 10.0, 25.0, 50.0, 100.0)


@dataclass(frozen=True)
class Errors:
    """Factors for the inputs, one row per variant and one column per reach. 1 means: as in the file."""

    rain: np.ndarray
    threshold: np.ndarray
    people: np.ndarray
    assets: np.ndarray
    vulnerability: np.ndarray
    cost: np.ndarray

    @classmethod
    def none(cls, reaches: int) -> Errors:
        return cls(*(np.ones((1, reaches)) for _ in range(6)))

    @classmethod
    def draw(cls, fraction: float, variants: int, reaches: int, seed: int) -> Errors:
        """Independent errors, evenly spread between -fraction and +fraction for every reach and every input."""
        rng = np.random.default_rng(seed)
        return cls(*(rng.uniform(1.0 - fraction, 1.0 + fraction, (variants, reaches)) for _ in range(6)))


@dataclass(frozen=True)
class Place:
    """Effect of one storage size at one place. Arrays have one value per variant.

    `risk_before` and `risk_after` are sums over the place and everything downstream, the only part that can change.
    `risk_of_the_river` is the sum over all reaches without new storage, the same base for all percentages.
    """

    node_id: str
    storage_mcm: float
    cost_m_eur: np.ndarray
    risk_before: np.ndarray
    risk_after: np.ndarray
    risk_of_the_river: np.ndarray
    peak_before: np.ndarray
    peak_after: np.ndarray
    people_relieved: np.ndarray

    @property
    def points_removed(self) -> np.ndarray:
        return self.risk_before - self.risk_after

    @property
    def reduction_percent(self) -> np.ndarray:
        """Points removed as a share of the risk of the whole river."""
        return 100.0 * self.points_removed / self.risk_of_the_river

    @property
    def score(self) -> np.ndarray:
        """Risk points less for one million euro."""
        return self.points_removed / self.cost_m_eur


def risk_points(
    network: RiverNetwork, flows: dict[str, NodeFlow], storm: Storm, errors: Errors, hours: float = 120.0
) -> np.ndarray:
    """Risk from 0 to 100 for every variant and reach, with the weights of the hackathon and hourly flows."""
    nodes = list(network.nodes.values())
    peak = np.stack([flows[n.id].outflow.max(axis=-1) for n in nodes], axis=-1)
    volume = np.stack([flows[n.id].outflow.sum(axis=-1) for n in nodes], axis=-1) * SECONDS / 1e6
    threshold = np.array([n.safe_peak_m3s for n in nodes]) * errors.threshold
    safe_volume = threshold * hours * SECONDS / 1e6 * 0.38
    wet = np.array([storm.saturation[n.id] for n in nodes])
    hazard = (
        0.58 * np.maximum(peak - threshold, 0.0) / threshold
        + 0.24 * np.maximum(volume - safe_volume, 0.0) / np.maximum(safe_volume, 1.0)
        + 0.18 * wet
    )
    people = np.array([n.exposure_population for n in nodes]) * errors.people
    assets = np.array([n.exposure_asset_m_eur for n in nodes]) * errors.assets
    exposure = 0.58 * people / people.max(axis=-1, keepdims=True) + 0.42 * assets / assets.max(axis=-1, keepdims=True)
    raw = hazard * exposure * np.array([n.vulnerability for n in nodes]) * errors.vulnerability
    return 100.0 * (1.0 - np.exp(-raw / 0.9))


def rank_places(
    network: RiverNetwork,
    storm: Storm,
    *,
    sizes: tuple[float, ...] = SIZES_MCM,
    errors: Errors | None = None,
    parameters: RoutingParameters | None = None,
    runoff_scale: float = 1.0,
) -> list[Place]:
    """Puts every storage size at every allowed place and carries the storm through the river each time."""
    order = list(network.nodes)
    errors = errors or Errors.none(len(order))
    policy = RetentionPolicy.from_network(network)
    rain = {node: storm.rain[node] * errors.rain[:, [i]] for i, node in enumerate(order)}
    local = local_inflow(network, rain, storm.saturation, runoff_scale)
    before = route(network, local, parameters=parameters)
    risk_before = risk_points(network, before, storm, errors)
    threshold = np.array([n.safe_peak_m3s for n in network.nodes.values()]) * errors.threshold
    places = []
    for column, (node_id, node) in enumerate(network.nodes.items()):
        if not node.candidate_allowed:
            continue
        below = downstream_closure(network, node_id)
        columns = [order.index(item) for item in below]
        untouched = {item: before[item] for item in order if item not in below}
        for size in sizes:
            after = route(network, local, new_storage={node_id: size}, parameters=parameters, upstream=untouched)
            risk_after = risk_points(network, after, storm, errors)
            relieved = np.zeros(len(risk_after))
            for i in columns:
                was, now = (flow[order[i]].outflow.max(axis=-1) for flow in (before, after))
                people = network.nodes[order[i]].exposure_population
                relieved += people * ((was > threshold[:, i]) & (now <= threshold[:, i]))
            cost, _ = estimate_retention_cost_m_eur(node=node, storage_mcm=size, policy=policy)
            places.append(
                Place(
                    node_id,
                    size,
                    cost * errors.cost[:, column],
                    risk_before[:, columns].sum(axis=-1),
                    risk_after[:, columns].sum(axis=-1),
                    risk_before.sum(axis=-1),
                    before[node_id].outflow.max(axis=-1),
                    after[node_id].outflow.max(axis=-1),
                    relieved,
                )
            )
    return places


def first_place_share(places: list[Place], size: float) -> dict[str, float]:
    """How often each place has the best score among places with the same storage size."""
    same = [place for place in places if place.storage_mcm == size]
    winner = np.argmax([place.score for place in same], axis=0)
    return {place.node_id: float(np.mean(winner == i)) for i, place in enumerate(same)}


def robustness(
    network: RiverNetwork, storm: Storm, fraction: float, *, variants: int = 1000, seed: int = 2024, size: float = 10.0
) -> dict[str, float]:
    """Share of first places when every input of every reach is wrong by up to `fraction`."""
    errors = Errors.draw(fraction, variants, len(network.nodes), seed)
    return first_place_share(rank_places(network, storm, sizes=(size,), errors=errors), size)


def break_even(network: RiverNetwork, storm: Storm, node_id: str, *, size: float = 10.0) -> float:
    """Factor for people and assets at `node_id` at which another place takes over. 0 when that never happens."""
    low, high = 0.0, 1.0

    def still_first(factor: float) -> bool:
        node = network.nodes[node_id]
        changed = replace(
            node,
            exposure_population=node.exposure_population * factor,
            exposure_asset_m_eur=node.exposure_asset_m_eur * factor,
        )
        share = first_place_share(
            rank_places(replace(network, nodes={**network.nodes, node_id: changed}), storm, sizes=(size,)), size
        )
        return share[node_id] == 1.0

    if still_first(0.0):
        return 0.0
    for _ in range(12):
        middle = (low + high) / 2.0
        low, high = (low, middle) if still_first(middle) else (middle, high)
    return high


def model_area_km2(network: RiverNetwork, node_id: str) -> float:
    """Land that drains to a reach, as entered in the network."""
    return sum(network.nodes[item].area_km2 for item in upstream_closure(network, node_id))
