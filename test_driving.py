import unittest
from copy import copy
from dataclasses import replace
from math import atan, cos, degrees, sin
from unittest.mock import patch

from driving import CARS, Vehicle, tire_forces


def drive(car, seconds, **controls):
    for _ in range(round(120 * seconds)):
        car.step(1 / 120, **controls)


class VehicleTest(unittest.TestCase):
    def test_powered_keyboard_turn_stays_planted(self):
        car = Vehicle(CARS[0], vy=14, gear=2)
        drive(car, 2, throttle=1, steer=1)
        self.assertLess(abs(degrees(car.beta)), 18)
        self.assertGreater(degrees(car.heading), 25)
        self.assertGreater(car.speed, 12)

    def test_friction_circle_dry_and_wet_limits(self):
        for mu in (1, .66):
            limit = mu * 4000
            fx, fy = tire_forces(3000, -4000, limit)
            self.assertAlmostEqual((fx / limit)**2 + (fy / limit)**2, 1)
            self.assertAlmostEqual(fx, .6 * limit)
            self.assertAlmostEqual(fy, -.8 * limit)

    def test_friction_circle_saturates_combined_traction(self):
        self.assertEqual(tire_forces(11, 0, 10), (10, 0))
        fx, fy = tire_forces(11, 6, 10)
        self.assertLess(fx, 10)
        self.assertGreater(fy, 0)

    def test_braking_distance_is_shorter_with_more_grip(self):
        distances = []
        for grip in (1.0, .66):
            car = Vehicle(CARS[0], vy=20)
            drive(car, 8, brake=1, grip=grip)
            self.assertLess(car.speed, .01)
            distances.append(car.y)
        self.assertTrue(21 < distances[0] < 24, distances)
        self.assertTrue(30 < distances[1] < 34, distances)
        for grip, bounds in ((.56, (34, 39)), (.56 * .66, (48, 54))):
            car = Vehicle(CARS[0], vy=20)
            drive(car, 8, brake=1, grip=grip)
            self.assertLess(car.speed, .01)
            self.assertTrue(bounds[0] < car.y < bounds[1], car.y)

    def test_beta_sign_and_traction_saturation(self):
        car = Vehicle(CARS[0], heading=0.0, vx=2.0, vy=10.0)
        self.assertAlmostEqual(car.beta, atan(.2))
        car.vx *= -1
        self.assertAlmostEqual(car.beta, -atan(.2))
        straight, corner = (Vehicle(CARS[0], vy=5, throttle_input=1) for _ in range(2))
        corner.steering = .4
        drive(straight, 1 / 120, throttle=1, grip=.66)
        drive(corner, 1 / 120, throttle=1, steer=1, grip=.66)
        self.assertLess(corner.longitudinal_acceleration, straight.longitudinal_acceleration)
        self.assertGreater(corner.yaw_rate, 0)

    def test_load_transfer_and_handbrake_change_axle_budgets(self):
        for grip in (1, .66):
            wheel_budget = grip * CARS[0].mass * 9.81
            for ax, handbrake in ((3, False), (-3, False), (0, True)):
                car = Vehicle(CARS[0], vy=10, longitudinal_acceleration=ax)
                with patch("driving.tire_forces", wraps=tire_forces) as limit:
                    drive(car, 1 / 120, handbrake=handbrake, grip=grip)
                front, rear = (call.args[2] for call in limit.call_args_list)
                if ax > 0:
                    self.assertLess(front, .57 * wheel_budget)
                if ax < 0:
                    self.assertGreater(front, .57 * wheel_budget)
                if handbrake:
                    self.assertAlmostEqual(front, .57 * wheel_budget)
                    self.assertLess(rear, .43 * wheel_budget)
                else:
                    self.assertAlmostEqual(front + rear, wheel_budget)

    def test_acceleration_automatic_shifts_and_braking(self):
        car = Vehicle(CARS[0])
        drive(car, 1, throttle=1)
        self.assertTrue(3.8 < car.speed < 4.2, car.speed)
        drive(car, 8, throttle=1)
        self.assertGreater(car.speed, 14)
        self.assertGreater(car.gear, 1)
        self.assertGreater(car.y, 70)
        drive(car, 5, brake=1)
        self.assertLess(car.speed, .01)

    def test_manual_gear_and_reverse(self):
        car = Vehicle(CARS[1])
        drive(car, 9, throttle=1)
        self.assertEqual(car.gear, 1)
        self.assertLess(car.speed, 12)
        car.shift(1)
        self.assertEqual(car.gear, 2)
        drive(car, 3, reverse=True, throttle=1)
        self.assertLess(car.vy, 0)

    def test_inertia_steering_handbrake_and_impact(self):
        normal, slide = Vehicle(CARS[0]), Vehicle(CARS[0])
        for car in (normal, slide):
            drive(car, 6, throttle=1)
        drive(normal, .75, steer=1)
        drive(slide, .75, steer=1, handbrake=True)
        self.assertLess(normal.x, 0)
        self.assertLess(slide.speed, normal.speed)
        self.assertNotEqual(slide.yaw_rate, normal.yaw_rate)
        slide.impact()
        self.assertGreater(slide.damage, 0)
        self.assertEqual(slide.speed, 0)

    def test_grip_and_damage_affect_acceleration(self):
        healthy, wet, damaged = Vehicle(CARS[3]), Vehicle(CARS[3]), Vehicle(CARS[3], damage=85)
        drive(healthy, 2, throttle=1)
        drive(wet, 2, throttle=1, grip=.5)
        drive(damaged, 2, throttle=1)
        self.assertGreater(healthy.speed, wet.speed)
        self.assertGreater(healthy.speed, damaged.speed)

    def test_input_smoothing_and_load_transfer(self):
        smooth = Vehicle(CARS[0])
        smooth.step(1 / 120, throttle=1)
        self.assertLess(smooth.throttle_input, 1)
        straight, corner = Vehicle(CARS[0]), Vehicle(CARS[0])
        drive(straight, 4, throttle=1)
        drive(corner, 4, throttle=1, steer=1)
        self.assertLess(corner.speed, straight.speed)

    def test_fwd_rwd_and_wet_cornering_measurements(self):
        fwd, rwd, wet = Vehicle(CARS[0]), Vehicle(CARS[1]), Vehicle(CARS[0])
        for car in (fwd, rwd, wet):
            drive(car, 5, throttle=1, steer=.7, grip=1 if car is not wet else .66)
        self.assertNotEqual(fwd.yaw_rate, rwd.yaw_rate)
        self.assertLess(abs(wet.yaw_rate), abs(fwd.yaw_rate))

    def test_equivalent_axles_diverge_when_accelerating_on_wet_dirt(self):
        spec = CARS[3]
        fwd = Vehicle(replace(spec, drive="FWD"))
        rwd = Vehicle(spec)
        for car in (fwd, rwd):
            drive(car, 2, throttle=1, grip=.56 * .66)
        self.assertEqual(fwd.x, rwd.x)
        self.assertGreater(rwd.speed, fwd.speed + .06)

    def test_handbrake_entry_powered_hold_and_countersteer_exit(self):
        for grip, handbrake_ticks, counter_ticks, min_beta in ((1, 57, 27, 14), (.66, 66, 33, 10)):
            with self.subTest(grip=grip):
                car = Vehicle(CARS[3], vy=14, gear=2, throttle_input=1)
                normal = copy(car)
                drive(normal, 2, throttle=1, steer=1, grip=grip)
                self.assertLess(abs(degrees(normal.beta)), 12)
                drive(car, .25, throttle=1, steer=1, grip=grip)
                drive(car, handbrake_ticks / 120, steer=1, handbrake=True, grip=grip)
                for tick in range(103):
                    car.step(1 / 120, throttle=1, steer=-1 if tick < counter_ticks else 0, grip=grip)
                    self.assertTrue(min_beta < degrees(car.beta) < 38, degrees(car.beta))
                    self.assertGreater(car.speed, 10)
                no_counter = copy(car)
                drive(car, .35, steer=-1, grip=grip)
                drive(car, .8, grip=grip)
                drive(no_counter, 1.15, grip=grip)
                self.assertLess(abs(degrees(car.beta)), 5)
                self.assertLess(abs(car.yaw_rate), .25)
                self.assertGreater(car.speed, 8)
                self.assertLess(abs(car.beta), abs(no_counter.beta))

    def test_loose_surface_lift_and_power_can_initiate_slip_without_handbrake(self):
        lift = Vehicle(CARS[3], vy=8, gear=2, throttle_input=1)
        drive(lift, 1, throttle=1, steer=1, grip=.56)
        already_coasting = copy(lift)
        already_coasting.throttle_input = 0
        drive(lift, .6, steer=1, grip=.56)
        drive(already_coasting, .6, steer=1, grip=.56)
        self.assertGreater(degrees(lift.beta), degrees(already_coasting.beta) + 2)

        power = Vehicle(CARS[3], vy=8)
        drive(power, 1, steer=1, grip=.56 * .66)
        drive(power, .8, throttle=1, steer=1, grip=.56 * .66)
        self.assertGreater(degrees(power.beta), 16)
        self.assertGreater(power.rear_slide, .25)

    def test_handbrake_does_not_turn_straight_car_by_itself(self):
        car = Vehicle(CARS[3], vy=14, gear=2)
        drive(car, .5, handbrake=True)
        drive(car, .8, throttle=1)
        self.assertEqual((car.x, car.heading, car.yaw_rate, car.beta), (0, 0, 0, 0))

    def test_contact_keeps_tangent_and_rejects_normal_motion(self):
        side, head = Vehicle(CARS[1], vx=2, vy=10), Vehicle(CARS[1], vy=10)
        side.contact(-1, 0)
        head.contact(0, -1)
        self.assertAlmostEqual(side.vy, 10)
        self.assertAlmostEqual(side.vx, 0)
        self.assertLess(head.speed, 2)
        self.assertGreater(head.damage, side.damage * 10)
        damage = head.damage
        head.contact(0, -1)
        self.assertEqual(head.damage, damage)

    def test_footprint_follows_body_axes_in_a_turn(self):
        car = Vehicle(CARS[0], x=4, y=-26, heading=.5)
        for x, y in car.footprint():
            dx, dy = x - car.x, y - car.y
            self.assertAlmostEqual(abs(-dx * sin(car.heading) + dy * cos(car.heading)), car.length * .46)
            self.assertAlmostEqual(abs(dx * cos(car.heading) + dy * sin(car.heading)), car.width * .48)


if __name__ == "__main__":
    unittest.main()
