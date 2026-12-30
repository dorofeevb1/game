import unittest
from math import remainder

from lighting import KEYFRAMES, LOCAL_RANGE, MAX_LOCAL_LIGHTS, light_state, nearby_lights
from rain import generate_drops
from world import ASPHALT_FINISH, CONCRETE_FINISH, GRAVEL_FINISH, WET_ASPHALT


class LightingTest(unittest.TestCase):
    def test_keyframes_and_midnight_are_continuous(self):
        for hour, *_ in KEYFRAMES:
            a, b = (light_state(hour + offset, .4) for offset in (-.001, .001))
            for first, last in ((a.ambient, b.ambient), (a.key, b.key), (a.sky, b.sky), (a.fog, b.fog)):
                for x, y in zip(first, last):
                    self.assertAlmostEqual(x, y, places=2)
            self.assertAlmostEqual(remainder(a.heading - b.heading, 360), 0, places=3)
            self.assertAlmostEqual(a.fixtures, b.fixtures, places=4)

    def test_distinct_palettes_with_visible_night_and_valid_fog(self):
        day, sunset, night, rain = (light_state(hour, wet) for hour, wet in ((13, 0), (18.4, 0), (22, 0), (22, 1)))
        self.assertGreater(sunset.key[0] - sunset.key[2], .5)
        self.assertGreater(night.key[2], night.key[0])
        self.assertGreater(night.fixtures, day.fixtures)
        self.assertLess(rain.fog[0], night.fog[0])
        for minute in range(0, 1440, 5):
            for wet in (0, .5, 1):
                state = light_state(minute / 60, wet)
                self.assertTrue(all(.20 <= channel <= 1 for channel in state.ambient))
                self.assertTrue(all(0 <= channel <= 1 for channel in state.key + state.sky))
                self.assertTrue(0 <= state.fixtures <= 1)
                self.assertTrue(60 <= state.fog[0] < state.fog[1] < 620)

    def test_light_budget_and_falloff(self):
        self.assertEqual(list(nearby_lights([(x, 0) for x in range(8, -1, -1)], 0, 0)),
                         list(range(8, 8 - MAX_LOCAL_LIGHTS, -1)))
        edge = nearby_lights([(0, 0), (LOCAL_RANGE - .01, 0), (LOCAL_RANGE, 0)], 0, 0)
        self.assertEqual(edge[0], 1)
        self.assertLess(edge[1], .0001)
        self.assertNotIn(2, edge)

    def test_material_roughness_and_rain_ranges(self):
        wet, concrete, asphalt, gravel = (mat.get_roughness() for mat in
                                          (WET_ASPHALT, CONCRETE_FINISH, ASPHALT_FINISH, GRAVEL_FINISH))
        self.assertTrue(0 < wet < concrete < asphalt < gravel <= 1)
        drops = generate_drops()
        self.assertEqual(len(drops), 180)
        for _, depth, z, length, speed in drops:
            self.assertTrue(-17 <= depth <= 26 and 0 <= z < 15)
            self.assertTrue(.19 <= length <= .54 and 7.5 <= speed <= 14)
        self.assertGreater(max(drop[4] for drop in drops) - min(drop[4] for drop in drops), 5)
