import unittest
from itertools import pairwise
from math import atan2, hypot

from direct.showbase.ShowBase import ShowBase
from panda3d.core import GeomVertexReader, NodePath

from driving import CARS, Vehicle
from progress import RACE_ROUTE
from world import (
    BACKDROP_SIZE,
    BOUNDS,
    LOCATIONS,
    ROAD_ROUTE,
    ROAD_Y,
    SIDE_ROADS,
    World,
)


class WorldVisualBoundsTest(unittest.TestCase):
    def test_visual_apron_extends_beyond_playable_bounds(self):
        min_x, max_x, min_y, max_y = BOUNDS
        self.assertGreater(BACKDROP_SIZE, max(max_x - min_x, max_y - min_y) * 3)

    def test_side_roads_are_bounded_and_touch_main_network(self):
        min_x, max_x, min_y, max_y = BOUNDS
        for _, x, start, end, width in SIDE_ROADS:
            self.assertGreaterEqual(x - width / 2, min_x)
            self.assertLessEqual(x + width / 2, max_x)
            self.assertGreaterEqual(min(start, end), min_y)
            self.assertLessEqual(max(start, end), max_y)
            self.assertTrue(any(abs(start - y) <= 6 or abs(end - y) <= 6 for y in ROAD_Y))


class DistrictGeometryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = ShowBase(windowType="none")
        cls.addClassCleanup(cls.app.destroy)
        cls.world = World(NodePath("test district"), cls.app.loader)

    def test_all_four_side_roads_are_clear_for_a_vehicle(self):
        self.assertEqual(len(SIDE_ROADS), 4)
        for _, x, start, end, width in SIDE_ROADS:
            for position in range(start, end + 1):
                for offset in (-width / 2 + 1.15, 0, width / 2 - 1.15):
                    with self.subTest(x=x + offset, y=position):
                        car = Vehicle(CARS[0], x + offset, position)
                        self.assertFalse(any(car.obstacle_contact(bounds) for bounds in self.world.obstacles))

    def test_side_street_mouths_have_surface_but_no_sidewalk_across_them(self):
        def contains(node_name, x, y):
            for path in self.world.root.find_all_matches(f"**/{node_name}"):
                for geom in path.node().get_geoms():
                    vertices = GeomVertexReader(geom.get_vertex_data(), "vertex")
                    while not vertices.is_at_end():
                        xs, ys, _ = zip(*(vertices.get_data3() for _ in range(4)))
                        if min(xs) < x < max(xs) and min(ys) < y < max(ys):
                            return True
            return False

        for kind, x, start, end, _ in SIDE_ROADS:
            contact_y, direction = (start, 1) if start > 0 else (end, -1)
            y = contact_y + direction * 6.85
            with self.subTest(x=x, y=y):
                self.assertTrue(contains(kind + " surface", x, y))
                self.assertFalse(contains("sidewalks", x, y))
                self.assertTrue(contains("sidewalks", x - 8, y))

    def test_rain_toggles_surface_water_without_changing_collisions(self):
        obstacles = self.world.obstacles.copy()
        self.addCleanup(self.world.set_raining, False)
        self.world.set_raining(True)
        overlay = self.world.root.find("puddles and wet patches")
        self.assertFalse(overlay.is_empty())
        self.assertFalse(overlay.is_hidden())
        self.world.set_raining(False)
        self.assertTrue(overlay.is_hidden())
        self.assertEqual(self.world.obstacles, obstacles)

    def test_traffic_race_and_jobs_keep_clearance_and_main_road_grip(self):
        points = [(x, y, 0) for x, y in LOCATIONS.values()]
        for route in (ROAD_ROUTE + (ROAD_ROUTE[0],), RACE_ROUTE):
            for (x, y), (a, b) in pairwise(route):
                steps, heading = round(hypot(a - x, b - y)), atan2(x - a, b - y)
                points.extend((x + i / steps * (a - x), y + i / steps * (b - y), heading) for i in range(steps + 1))
        for x, y, heading in points:
            with self.subTest(x=x, y=y):
                self.assertTrue(World.on_road(x, y))
                car = Vehicle(CARS[0], x, y, heading=heading)
                self.assertFalse(any(car.obstacle_contact(bounds) for bounds in self.world.obstacles))

    def test_fishing_yard_container_is_solid(self):
        car = Vehicle(CARS[0], -113, -97)
        self.assertTrue(any(car.obstacle_contact(bounds) for bounds in self.world.obstacles))


if __name__ == "__main__":
    unittest.main()
