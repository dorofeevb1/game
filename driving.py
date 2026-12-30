"""Asset-free planar vehicle simulation; +Y is north, distances are metres."""

from dataclasses import dataclass
from math import atan2, copysign, cos, hypot, radians, remainder, sin, sqrt, tau


@dataclass(frozen=True)
class CarSpec:
    name: str
    mass: float
    engine_force: float
    wheelbase: float
    drive: str
    automatic: bool
    color: tuple[float, float, float, float]


CARS = (
    CarSpec("Mizunagi 130", 925, 4350, 2.40, "FWD", True, (.17, .74, .73, 1)),
    CarSpec("Akebara 160", 1030, 5100, 2.44, "RWD", False, (.88, .22, .21, 1)),
    CarSpec("Yunagi Wagon", 1250, 5400, 2.58, "FWD", False, (.91, .70, .29, 1)),
    CarSpec("Kisaribi S", 1120, 6700, 2.48, "RWD", False, (.52, .31, .76, 1)),
    CarSpec("Kitashio L", 1470, 6350, 2.73, "RWD", True, (.83, .87, .92, 1)),
)
GEAR_FORCE = (1.0, .74, .55, .42, .34)
SHIFT_SPEEDS = (10, 17, 25, 34, 48)


def clamp(value, lower, upper):
    return min(upper, max(lower, value))


def tire_forces(fx, fy, limit):
    """Share mu*N between drive/braking and cornering without locking out steering."""
    if limit <= 0:
        return 0.0, 0.0
    fx *= limit / max(limit, hypot(fx, fy))
    lateral_limit = sqrt(max(0.0, limit**2 - fx**2))
    return fx, clamp(fy, -lateral_limit, lateral_limit)


@dataclass
class Vehicle:
    spec: CarSpec
    x: float = 0
    y: float = 0
    heading: float = 0
    vx: float = 0
    vy: float = 0
    yaw_rate: float = 0
    steering: float = 0
    throttle_input: float = 0
    brake_input: float = 0
    gear: int = 1
    damage: float = 0

    # Collision footprint is deliberately smaller than the visual mesh.
    length: float = 4.25
    width: float = 1.82
    longitudinal_acceleration: float = 0.0
    rear_slide: float = 0.0

    @property
    def speed(self):
        return hypot(self.vx, self.vy)

    @property
    def beta(self):
        """Signed heading minus velocity-vector angle (radians)."""
        if self.speed < 1e-9:
            return 0.0
        return remainder(self.heading - atan2(-self.vx, self.vy), tau)

    def shift(self, direction):
        if not self.spec.automatic:
            self.gear = int(clamp(self.gear + direction, 1, len(GEAR_FORCE)))

    def impact(self):
        self.damage = min(100, self.damage + max(0, self.speed - 2) * 2.0)
        self.vx = self.vy = self.yaw_rate = 0

    def contact(self, nx, ny, relative_speed=None):
        """Resolve one solid contact without erasing tangential momentum."""
        normal_speed = self.vx * nx + self.vy * ny
        if normal_speed < 0:
            restitution = .18 if normal_speed < -2 else 0.0
            impulse = -(1.0 + restitution) * normal_speed
            self.vx += nx * impulse
            self.vy += ny * impulse
        impact_speed = max(0.0, -(relative_speed if relative_speed is not None else normal_speed))
        self.damage = min(100, self.damage + impact_speed * impact_speed * .045)

    def footprint(self):
        """Four support points of the collision rectangle."""
        half_l, half_w = self.length * .46, self.width * .48
        cs, sn = cos(self.heading), sin(self.heading)
        return tuple((self.x - lx * sn + ly * cs, self.y + lx * cs + ly * sn)
                     for lx, ly in ((-half_l, -half_w), (-half_l, half_w),
                                    (half_l, -half_w), (half_l, half_w)))

    def obstacle_contact(self, bounds):
        """Return the minimum separating translation for car rectangle vs obstacle AABB."""
        x1, x2, y1, y2 = bounds
        dx, dy = self.x - (x1 + x2) / 2, self.y - (y1 + y2) / 2
        w, l = self.width * .48, self.length * .46
        a, b = (x2 - x1) / 2, (y2 - y1) / 2
        cs, sn = cos(self.heading), sin(self.heading)
        c, s = abs(cs), abs(sn)
        axes = ((1, 0, a + w * c + l * s), (0, 1, b + w * s + l * c),
                (cs, sn, w + a * c + b * s), (-sn, cs, l + a * s + b * c))
        nearest = None
        for nx, ny, radii in axes:
            offset = dx * nx + dy * ny
            depth = radii - abs(offset)
            if depth <= 0:
                return None
            if nearest is None or depth < nearest[2]:
                direction = copysign(1, offset)
                nearest = nx * direction, ny * direction, depth
        return nearest

    def step(self, dt, throttle=0.0, brake=0.0, steer=0.0, handbrake=False,
             grip=1.0, reverse=False):
        dt = clamp(dt, 0, 1 / 120)
        if not dt:
            return
        longitudinal = -self.vx * sin(self.heading) + self.vy * cos(self.heading)
        lateral = self.vx * cos(self.heading) + self.vy * sin(self.heading)
        speed = abs(longitudinal)
        steering_speed = self.speed
        countersteer = steer * lateral < 0
        steering_speed_scale = 9 * max(.62, sqrt(grip))
        steering_lock = 1.3 if countersteer and self.rear_slide > .15 else 1.0
        steering_target = clamp(steer, -1, 1) * radians(32) * steering_lock / (
            1 + (steering_speed / steering_speed_scale)**2)
        steering_response = 12 if steer * self.steering < 0 else 8.5
        self.steering += (steering_target - self.steering) * min(1, dt * steering_response)
        if self.spec.automatic and not reverse:
            self.gear += int(self.gear < len(GEAR_FORCE) and speed > SHIFT_SPEEDS[self.gear - 1])
            self.gear -= int(self.gear > 1 and speed < SHIFT_SPEEDS[self.gear - 2] - 3)
        if throttle and ((reverse and longitudinal > .15) or (not reverse and longitudinal < -.15)):
            brake, throttle = max(brake, throttle), 0
        throttle_target = clamp(throttle, 0, 1)
        throttle_drop = max(0.0, self.throttle_input - throttle_target)
        self.throttle_input += (throttle_target - self.throttle_input) * min(1, dt * 10)
        self.brake_input += (clamp(brake, 0, 1) - self.brake_input) * min(1, dt * 14)
        force = self.spec.engine_force * (.45 if reverse else GEAR_FORCE[self.gear - 1])
        limit = 9 if reverse else SHIFT_SPEEDS[self.gear - 1] + (6 if self.spec.automatic else 2)
        power = clamp((limit - speed) / (3 if reverse else 5), 0, 1)
        health = 1 - self.damage * .006
        mass, gravity = self.spec.mass, 9.81
        fwd = self.spec.drive == "FWD"
        drive_force = force * self.throttle_input * power * health * (-1 if reverse else 1)
        if brake or handbrake and not throttle_target:
            drive_force = 0.0
        # Positive heading turns left (+Y toward -X); body lateral is positive right.
        lf = lr = self.spec.wheelbase / 2
        front_lat = lateral - self.yaw_rate * lf
        rear_lat = lateral + self.yaw_rate * lr
        steer_angle = self.steering * min(speed, 1)
        cs, sn = cos(steer_angle), sin(steer_angle)
        front_slip = atan2(front_lat * cs + longitudinal * sn,
                           max(abs(longitudinal * cs - front_lat * sn), 1.0))
        rear_slip = atan2(rear_lat, max(speed, 1.0))
        # Use the previous step's realized acceleration, avoiding an implicit force/load solve.
        front_share = clamp((.57 if fwd else .50) - self.longitudinal_acceleration * .52
                            / (gravity * self.spec.wheelbase), .08, .92)
        front_load = mass * gravity * front_share
        rear_load = mass * gravity - front_load
        braking = self.brake_input * mass * 8.5 * grip
        parking = 3.8 * mass * grip if handbrake else 0.0
        direction = copysign(1, longitudinal) if speed > 1e-9 else 0.0
        brake_scale = min(1.0, mass * speed / (dt * (braking + parking))) if dt and braking + parking else 1.0
        front_fx = (drive_force if fwd else 0.0) - direction * brake_scale * braking * front_share
        rear_fx = (0.0 if fwd or handbrake else drive_force) - direction * brake_scale * (
            braking * (1 - front_share) + parking)
        # A rolling axle regains grip over time; a locked or spinning rear does not snap back.
        powered_slip = not fwd and rear_fx >= .68 * grip * rear_load and self.throttle_input > .6
        lift_slip = throttle_drop > .45 and abs(rear_slip) > .065
        slide_target = 0.0
        if longitudinal > 4:
            if handbrake:
                slide_target = 1.0
            elif lift_slip or powered_slip and (abs(rear_slip) > .30 or
                                               countersteer and abs(rear_slip) > .15):
                slide_target = .60
        self.rear_slide += (slide_target - self.rear_slide) * dt * (15 if handbrake else 5)
        rear_grip = 1 - .40 * self.rear_slide
        cornering = mass * 20 * grip
        front_fx, front_force = tire_forces(front_fx, -cornering * front_slip, grip * front_load)
        rear_fx, rear_force = tire_forces(rear_fx, -1.25 * cornering * rear_slip, grip * rear_load * rear_grip)
        front_fx, front_force = front_fx * cs + front_force * sn, front_force * cs - front_fx * sn
        self.longitudinal_acceleration = (front_fx + rear_fx) / mass
        longitudinal += dt * self.longitudinal_acceleration
        lateral += dt * (front_force + rear_force) / mass
        inertia = self.spec.mass * (self.spec.wheelbase**2 + 1.7**2) / 12
        self.yaw_rate += dt * (rear_force * lr - front_force * lf) / inertia
        self.yaw_rate *= max(0.0, 1 - dt * (.55 + grip * .35))
        slowdown = .20 + .0035 * speed**2
        longitudinal = copysign(max(0, abs(longitudinal) - dt * slowdown), longitudinal)
        self.vx = lateral * cos(self.heading) - longitudinal * sin(self.heading)
        self.vy = lateral * sin(self.heading) + longitudinal * cos(self.heading)
        self.heading += self.yaw_rate * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
