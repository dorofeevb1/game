"""Small versioned save format and data-only job definitions."""

import json
from dataclasses import dataclass
from itertools import pairwise
from math import atan2, degrees, hypot, isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile

from driving import CARS

# Race follows the same road grid as traffic, with a different start and finish.
RACE_ROUTE = ((-85, 25), (-85, 75), (85, 75), (85, -75), (-85, -75), (-85, -98))
RIVAL_SPEED = 9.5


def follow(route, distance, loop=False):
    """Interpolate a non-empty route with at least two distinct waypoints."""
    points = route + (route[0],) if loop else route
    legs = [(a, b, hypot(b[0] - a[0], b[1] - a[1])) for a, b in pairwise(points) if a != b]
    if loop:
        distance %= sum(length for _, _, length in legs)
    for (x, y), (end_x, end_y), length in legs:
        heading = degrees(atan2(x - end_x, end_y - y))
        if distance < length:
            fraction = distance / length
            return x + (end_x - x) * fraction, y + (end_y - y) * fraction, heading, False
        distance -= length
    return end_x, end_y, heading, True


@dataclass(frozen=True)
class Job:
    title: str
    origin: str
    targets: tuple[str | tuple[int, int], ...]
    reward: int
    reputation: int


JOBS = (
    Job("Parcel Run", "depot", ("service",), 180, 1),
    Job("Coastal Taxi", "station", ("overlook",), 220, 2),
    Job("Harbor Sprint", "depot", RACE_ROUTE[1:-1] + ("finish",), 420, 3),
)


@dataclass
class Profile:
    car: int = 0
    money: int = 350
    reputation: int = 0


def write_save(path: Path, profile, vehicle, hour, raining):
    payload = {
        "version": 1, "car": profile.car, "money": profile.money, "reputation": profile.reputation,
        "x": vehicle.x, "y": vehicle.y, "heading": vehicle.heading, "damage": vehicle.damage,
        "hour": hour, "raining": raining,
    }
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(payload, handle, allow_nan=False, indent=2)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def read_save(path: Path, bounds):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError("unsupported save version")
    for key in ("car", "money", "reputation"):
        if type(data.get(key)) is not int or data[key] < 0:
            raise ValueError(f"invalid {key}")
    if data["car"] >= len(CARS) or type(data.get("raining")) is not bool:
        raise ValueError("invalid car or weather")
    min_x, max_x, min_y, max_y = bounds
    for key, lower, upper in (("x", min_x, max_x), ("y", min_y, max_y), ("heading", -7, 7),
                              ("damage", 0, 100), ("hour", 0, 24)):
        value = data.get(key)
        if type(value) not in (int, float) or not lower <= value <= upper or not isfinite(value):
            raise ValueError(f"invalid {key}")
    return Profile(data["car"], data["money"], data["reputation"]), data
