import unittest

from effects import PROFILES, SURFACE_EFFECTS, SurfaceEffects


class SurfaceEffectsTest(unittest.TestCase):
    def test_surface_matrix(self):
        self.assertEqual(SurfaceEffects.surface(False, True), "tire_smoke")
        self.assertEqual(SurfaceEffects.surface(False, False), "dry_dust")
        self.assertEqual(SurfaceEffects.surface(True, True), "road_spray")
        self.assertEqual(SurfaceEffects.surface(True, False), "mud_splash")
        self.assertEqual(len(SURFACE_EFFECTS), 4)

    def test_motion_and_slip_gate(self):
        choose = SurfaceEffects.select
        self.assertIsNone(choose(True, False, 3.99, True))
        self.assertIsNone(choose(False, True, 18, False))
        self.assertEqual(choose(False, True, 18, True), "tire_smoke")
        self.assertEqual(choose(False, False, 4, False), "dry_dust")
        self.assertEqual(choose(True, True, 10, False), "road_spray")
        self.assertEqual(choose(True, False, 10, False), "mud_splash")

    def test_profile_bounds(self):
        for color, life, radius, expansion, lift, gravity, drift in PROFILES.values():
            self.assertTrue(all(0 < channel < 1 for channel in color))
            self.assertTrue(0 < life < 1 and 0 < radius < radius + expansion * life < 1)
            self.assertTrue(0 < lift < 2 and -.2 < gravity < 8 and 0 < drift < 5)


if __name__ == "__main__":
    unittest.main()
