"""Small, dependency-free vehicle surface-effect pool for Panda3D."""

from random import Random

from panda3d.core import LineSegs, TransparencyAttrib

SURFACE_EFFECTS = ("tire_smoke", "dry_dust", "road_spray", "mud_splash")


class SurfaceEffects:
    """Recycle short line particles; caller supplies vehicle state each frame."""

    def __init__(self, parent, capacity=72, seed=19):
        self.root = parent.attach_new_node("surface effects")
        self.root.set_transparency(TransparencyAttrib.M_alpha)
        self.root.set_light_off()
        self.root.set_depth_write(False)
        self.pool = []
        self.rng = Random(seed)
        for _ in range(capacity):
            node = self.root.attach_new_node("particle")
            node.hide()
            self.pool.append([node, 0.0, 0.0])

    @staticmethod
    def surface(raining, on_road):
        if raining:
            return "road_spray" if on_road else "mud_splash"
        return "tire_smoke" if on_road else "dry_dust"

    def emit(self, x, y, z, heading, kind, amount=1):
        colors = {"tire_smoke": (.72, .72, .68, .42), "dry_dust": (.67, .48, .27, .48),
                  "road_spray": (.72, .84, .92, .48), "mud_splash": (.38, .25, .14, .55)}
        for _ in range(min(amount, len(self.pool))):
            node, _, _ = self.pool.pop(0)
            lines = LineSegs("surface particle")
            lines.set_thickness(3)
            lines.set_color(*colors[kind])
            lines.move_to(0, 0, 0)
            lines.draw_to(self.rng.uniform(-.45, .45), self.rng.uniform(-.75, -.15), self.rng.uniform(.08, .36))
            for child in node.get_children():
                child.remove_node()
            node.attach_new_node(lines.create())
            node.set_pos(x, y, z)
            node.set_h(heading)
            node.set_color_scale(1, 1, 1, 1)
            node.show()
            self.pool.append([node, .38, self.rng.uniform(.8, 1.4)])

    def update(self, dt):
        for row in self.pool:
            node, life, drift = row
            if life <= 0:
                continue
            row[1] = life = max(0.0, life - dt)
            if life == 0:
                node.hide()
                for child in node.get_children():
                    child.remove_node()
                continue
            node.set_z(node.get_z() + dt * drift)
            node.set_color_scale(1, 1, 1, life / .38)
