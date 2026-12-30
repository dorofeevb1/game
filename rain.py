"""Deterministic rain layout data, independent of Panda3D rendering."""

from random import Random


def generate_drops(count=180, seed=86):
    """Return sparse drops with varied depth, length, and fall speed."""
    rng = Random(seed)
    return tuple(
        (rng.uniform(-20, 20), rng.uniform(-24, 24), rng.uniform(1, 17),
         rng.uniform(.45, 1.15), rng.uniform(7.5, 14.0))
        for _ in range(count)
    )
