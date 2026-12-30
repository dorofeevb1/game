"""Bounded soft particles spawned at vehicle wheel contacts."""

from collections import deque
from math import cos, radians, sin
from random import Random

from panda3d.core import Vec3

from lighting import soft_card

# Color, lifespan, start radius, expansion, upward speed, gravity, backwards drift.
PROFILES = {
    "tire_smoke": ((.70, .72, .75, .35), .68, .20, .64, .82, -.15, 2.4),
    "dry_dust": ((.65, .49, .31, .40), .60, .15, .55, .55, .22, 3.2),
    "road_spray": ((.64, .74, .82, .42), .30, .11, .38, 1.65, 5.5, 4.5),
    "mud_splash": ((.37, .25, .15, .56), .36, .075, .19, 1.32, 7.5, 3.6),
}
SURFACE_EFFECTS = tuple(PROFILES)


class SurfaceEffects:
    def __init__(self, parent, capacity=72, seed=19):
        self.root = parent.attach_new_node("surface effects")
        self.pool = deque()
        self.rng = Random(seed)
        for _ in range(capacity):
            node = soft_card(self.root, "particle")
            node.set_billboard_point_eye()
            node.hide()
            self.pool.append([node, 0, None, None])

    @staticmethod
    def surface(raining, on_road):
        if raining:
            return "road_spray" if on_road else "mud_splash"
        return "tire_smoke" if on_road else "dry_dust"

    @staticmethod
    def select(raining, paved, speed, slipping):
        if speed < 4 or (paved and not raining and not slipping):
            return None
        return SurfaceEffects.surface(raining, paved)

    def emit(self, x, y, z, heading, kind, amount=1):
        color, life, radius, _, lift, _, drift = PROFILES[kind]
        for _ in range(min(amount, len(self.pool))):
            row = self.pool.popleft()
            node = row[0]
            angle = radians(heading + self.rng.uniform(-30, 30))
            velocity = Vec3(sin(angle) * drift, -cos(angle) * drift, lift * self.rng.uniform(.65, 1.35))
            node.set_pos(x, y, z)
            node.set_scale(radius)
            node.set_color(*color)
            node.show()
            row[1:] = [life, velocity, kind]
            self.pool.append(row)

    def update(self, dt):
        for row in self.pool:
            node, remaining, velocity, kind = row
            if remaining <= 0:
                continue
            color, life, radius, expansion, _, gravity, _ = PROFILES[kind]
            remaining = row[1] = max(0, remaining - dt)
            if remaining == 0:
                node.hide()
                continue
            velocity.z -= gravity * dt
            node.set_pos(node.get_pos() + velocity * dt)
            node.set_z(max(.035, node.get_z()))
            node.set_scale(radius + (life - remaining) * expansion)
            node.set_color(*color[:3], color[3] * (remaining / life) ** 1.4)
