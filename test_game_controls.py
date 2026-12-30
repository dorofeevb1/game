"""Exercise the bound Panda3D keyboard events and actual game task offscreen."""

import unittest
from math import atan2, cos, degrees, hypot, sin
from unittest.mock import patch

from panda3d.core import ClockObject, loadPrcFileData

from driving import CARS, Vehicle
from main import Shiosaki
from world import LOCATIONS, World


class GameControlsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        loadPrcFileData("Control checks", "window-type offscreen\nwin-size 320 180\naudio-library-name null")
        cls.app = Shiosaki()
        cls.addClassCleanup(cls.app.destroy)
        cls.clock = ClockObject.get_global_clock()
        cls.addClassCleanup(cls.clock.set_mode, cls.clock.get_mode())
        cls.clock.set_mode(ClockObject.M_non_real_time)
        cls.clock.set_dt(1 / 60)

    def key(self, action, pressed=True):
        self.app.messenger.send(self.app.keys[action] + ("" if pressed else "-up"))
        if action in self.app.held:
            self.assertEqual(self.app.held[action], pressed)

    def advance(self, seconds):
        for _ in range(round(60 * seconds)):
            self.app.taskMgr.step()

    def test_01_fresh_spawn_brake_reverse_release_and_camera(self):
        app, car = self.app, self.app.car
        x, y = LOCATIONS["garage"]
        self.advance(.25)
        self.assertLess(hypot(car.x - x, car.y - y), .01)
        self.key("accelerate")
        self.advance(1.7)
        speed = car.speed
        print(f"spawn exit: dx={car.x - x:.2f} dy={car.y - y:.2f} speed={speed:.2f} damage={car.damage:.2f}")
        self.assertGreater(car.y - y, 4)
        self.assertLess(abs(car.x - x), .1)
        self.assertEqual(car.damage, 0)
        self.key("accelerate", False)
        self.advance(.25)
        coasting_speed = car.speed
        self.advance(.5)
        self.assertLess(car.throttle_input, .01)
        self.assertLess(car.speed, coasting_speed)
        self.key("brake_reverse")
        self.advance(.5)
        self.assertLess(abs(car.vy), speed / 2)
        self.advance(1.7)
        print(f"reverse: vy={car.vy:.2f}, y={car.y:.2f}")
        self.assertLess(car.vy, -1)
        self.key("brake_reverse", False)
        speed = car.speed
        self.advance(.5)
        self.assertLess(car.speed, speed)
        chase = app.camera.get_pos()
        self.key("camera")
        self.advance(1 / 60)
        self.assertTrue(app.first_person)
        self.assertGreater((app.camera.get_pos() - chase).length(), 5)
        self.key("camera")
        self.advance(1 / 60)
        self.assertFalse(app.first_person)

    def test_02_left_right_trajectories(self):
        app = self.app
        app.car = car = Vehicle(CARS[0], 0, -50)
        self.key("left")
        self.advance(.5)
        self.key("left", False)
        with self.subTest(speed_time=0):
            self.assertLess(hypot(car.x, car.y + 50), .005)
            self.assertLess(abs(degrees(car.heading)), .5)
        for speed_time in (.45, 2.4):
            for action, sign in (("left", -1), ("right", 1)):
                with self.subTest(speed_time=speed_time, action=action):
                    # The northbound centre lane has room for a mirrored maneuver.
                    app.car = car = Vehicle(CARS[0], 0, -50)
                    self.key("accelerate")
                    self.advance(speed_time)
                    start_y, start_speed = car.y, car.speed
                    self.key(action)
                    self.advance(1.15)
                    self.key(action, False)
                    self.key("accelerate", False)
                    forward = car.vy * cos(car.heading) - car.vx * sin(car.heading)
                    slip = degrees(atan2(car.vx * cos(car.heading) + car.vy * sin(car.heading), forward))
                    print(f"{action} at {start_speed:.2f}m/s: dx={car.x:.2f} dy={car.y-start_y:.2f} "
                          f"heading={degrees(car.heading):.1f} slip={slip:.1f} damage={car.damage:.2f}")
                    self.assertGreater(sign * car.x, .6)
                    self.assertGreater(car.y - start_y, .7)
                    self.assertGreater(-sign * degrees(car.heading), 4)
                    self.assertLess(abs(slip), 25)
                    self.assertEqual(car.damage, 0)
                    self.advance(.5)
                    self.assertLess(abs(car.steering), .04)

    def test_drive_step_does_not_drop_time_for_larger_intervals(self):
        speeds = []
        self.key("accelerate")
        try:
            for fps in (30, 60, 120):
                self.app.car = Vehicle(CARS[0], 0, -50)
                for _ in range(fps):
                    self.app.drive_step(1 / fps)
                speeds.append(self.app.car.speed)
        finally:
            self.key("accelerate", False)
        self.assertLess(max(speeds) - min(speeds), .03, speeds)

    def test_wall_contact_with_car_flank_between_footprint_corners(self):
        app = self.app
        app.car = car = Vehicle(CARS[0], x=.9, y=-50, vx=-3, vy=9)
        with patch.object(app.world, "obstacles", [(-2, .2, -50.45, -49.55)]), \
             patch.object(app, "traffic_pos", []):
            app.resolve_contacts()
            self.assertGreater(min(x for x, _ in car.footprint()), .19)
            self.assertGreaterEqual(car.vx, 0)
            self.assertAlmostEqual(car.vy, 9)
            damage = car.damage
            self.key("accelerate")
            try:
                for _ in range(60):
                    app.drive_step(1 / 120)
            finally:
                self.key("accelerate", False)
            self.assertGreater(car.y, -46)
            self.assertGreater(car.speed, 9)
            self.assertEqual(car.damage, damage)

    def test_head_on_contact_can_reverse_clear_using_bound_key(self):
        app = self.app
        app.car = car = Vehicle(CARS[0], y=-50, vy=10)
        with patch.object(app.world, "obstacles", [(-2, 2, -48.1, -47.7)]), \
             patch.object(app, "traffic_pos", []):
            app.resolve_contacts()
            self.assertLess(car.vy, 0)
            self.assertGreater(car.damage, 4)
            self.key("brake_reverse")
            try:
                for _ in range(120):
                    app.drive_step(1 / 120)
            finally:
                self.key("brake_reverse", False)
            self.assertLess(car.y, -52)
            self.assertLess(car.vy, -2)

    def test_messenger_handbrake_and_countersteer_drift(self):
        app = self.app
        for action in ("accelerate", "handbrake", "left", "right"):
            self.addCleanup(self.key, action, False)
        with patch.object(app.world, "obstacles", []), patch.object(app, "raining", False), \
             patch.object(World, "on_road", return_value=True), patch.object(app, "traffic_pos", []), \
             patch.object(app, "update_traffic"):
            app.car = car = Vehicle(CARS[3], 0, -50, vy=14, gear=2, throttle_input=1)
            self.key("accelerate")
            self.key("left")
            self.advance(.25)
            self.key("accelerate", False)
            self.key("handbrake")
            self.advance(27 / 60)
            self.key("handbrake", False)
            self.key("left", False)
            self.key("accelerate")
            self.key("right")
            self.advance(14 / 60)
            self.key("right", False)
            for _ in range(37):
                self.advance(1 / 60)
                self.assertGreater(degrees(car.beta), 13)
                self.assertGreater(car.speed, 9.5)
            self.key("accelerate", False)
            self.key("right")
            self.advance(.35)
            self.key("right", False)
            self.advance(.8)
            self.assertLess(abs(degrees(car.beta)), 6)
            self.assertGreater(car.speed, 7.5)
            self.assertEqual(car.damage, 0)

    def test_03_handbrake_slows_without_moving_from_rest(self):
        app = self.app
        app.car = car = Vehicle(CARS[0], 0, -50)
        self.key("handbrake")
        self.advance(.5)
        stopped_displacement = abs(car.y + 50)
        self.key("handbrake", False)
        self.key("accelerate")
        self.advance(2)
        speed = car.speed
        self.key("accelerate", False)
        self.key("handbrake")
        self.advance(.65)
        self.key("handbrake", False)
        print(f"handbrake: stopped travel={stopped_displacement:.3f}m speed={speed:.2f}->{car.speed:.2f}")
        self.assertLess(stopped_displacement, .005)
        self.assertLess(car.speed, speed - 1.5)

    def test_surface_particles_emit_and_expire_in_drive_task(self):
        app = self.app
        effects = app.surface_effects
        for rain, x, key, kind in ((False, 0, "accelerate", "tire_smoke"),
                                   (False, 25, "accelerate", "dry_dust"),
                                   (True, 0, "handbrake", "road_spray"),
                                   (True, 25, "handbrake", "mud_splash")):
            with self.subTest(kind=kind), patch.object(effects, "emit", wraps=effects.emit) as emit:
                app.raining = rain
                app.car = Vehicle(CARS[0], x, -50, vy=3)
                self.key(key)
                try:
                    self.advance(1 / 60)
                    emit.assert_not_called()
                    app.car.vy = 12
                    self.advance(1 / 60)
                    self.assertEqual([call.args[4] for call in emit.call_args_list], [kind, kind])
                    self.assertTrue(any(life > 0 and not node.is_hidden() for node, life, _ in effects.pool))
                finally:
                    self.key(key, False)
                self.advance(.5)
                self.assertTrue(all(node.is_hidden() and not node.get_num_children() and life == 0
                                    for node, life, _ in effects.pool))
