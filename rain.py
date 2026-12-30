"""Deterministic rain layout data, independent of Panda3D rendering."""

from random import Random


def generate_drops(count=180, seed=86):
    """Return sparse drops with varied depth, length, and fall speed."""
    rng = Random(seed)
    return tuple(
        (rng.uniform(-15, 15), rng.uniform(-17, 26), rng.uniform(0, 15),
         rng.uniform(.19, .54), rng.uniform(7.5, 14.0))
        for _ in range(count)
    )
