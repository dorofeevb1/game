import unittest

from effects import SURFACE_EFFECTS, SurfaceEffects


class SurfaceEffectsTest(unittest.TestCase):
    def test_surface_matrix(self):
        self.assertEqual(SurfaceEffects.surface(False, True), "tire_smoke")
        self.assertEqual(SurfaceEffects.surface(False, False), "dry_dust")
        self.assertEqual(SurfaceEffects.surface(True, True), "road_spray")
        self.assertEqual(SurfaceEffects.surface(True, False), "mud_splash")
        self.assertEqual(len(SURFACE_EFFECTS), 4)


if __name__ == "__main__":
    unittest.main()
