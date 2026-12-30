import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from driving import CARS, Vehicle
from progress import JOBS, RACE_ROUTE, Profile, follow, read_save, write_save


class RouteTest(unittest.TestCase):
    def test_rival_follows_checkpoints_and_finishes(self):
        self.assertEqual(JOBS[2].targets[:-1], RACE_ROUTE[1:-1])
        self.assertEqual(follow(RACE_ROUTE, 35), (-85, 60, 0, False))
        self.assertEqual(follow(RACE_ROUTE, 60), (-75, 75, -90, False))
        self.assertEqual(follow(RACE_ROUTE, 1000), (-85, -98, 180, True))

    def test_loop_wraps(self):
        route = ((0, 0), (0, 10), (10, 10), (10, 0))
        self.assertEqual(follow(route, 52, loop=True), (2, 10, -90, False))


class SaveTest(unittest.TestCase):
    def test_round_trip_and_corrupt_document(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "save.json"
            profile = Profile(2, 170, 3)
            write_save(path, profile, Vehicle(CARS[2], x=4, damage=22), 19, True)
            loaded, data = read_save(path, (-10, 10, -10, 10))
            self.assertEqual(loaded, profile)
            self.assertEqual(data["damage"], 22)
            self.assertTrue(data["raining"])
            data["x"] = 1000
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid x"):
                read_save(path, (-10, 10, -10, 10))

    def test_failed_write_keeps_previous_save(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "save.json"
            car = Vehicle(CARS[0])
            write_save(path, Profile(), car, 9, False)
            before = path.read_bytes()
            with self.assertRaises(ValueError):
                write_save(path, Profile(), car, float("nan"), False)
            self.assertEqual(list(path.parent.iterdir()), [path])
            self.assertEqual(path.read_bytes(), before)
