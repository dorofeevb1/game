"""Panda3D entry point for the Shiosaki Drive prototype."""

import json
import sys
from math import ceil, cos, degrees, hypot, pi, remainder, sin
from pathlib import Path
from random import Random

try:
    from direct.gui.DirectGui import DirectFrame
    from direct.gui.OnscreenText import OnscreenText
    from direct.showbase.ShowBase import ShowBase
    from panda3d.core import (
        AmbientLight,
        ClockObject,
        DirectionalLight,
        Filename,
        Fog,
        LineSegs,
        Material,
        PointLight,
        TextNode,
        Texture,
        TransparencyAttrib,
        Vec3,
        loadPrcFileData,
    )
except ModuleNotFoundError as error:
    if error.name not in {"panda3d", "direct"}:
        raise
    raise SystemExit("Panda3D not installed. See README.md for Windows setup.") from None

from driving import CARS, Vehicle, clamp
from effects import SurfaceEffects
from rain import generate_drops
from progress import (
    JOBS,
    RACE_ROUTE,
    RIVAL_SPEED,
    Profile,
    follow,
    read_save,
    write_save,
)
from world import BOUNDS, LOCATIONS, ROAD_ROUTE, World, peak

HERE = Path(__file__).resolve().parent
SAVE_FILE = HERE / "save.json"
STEP = 1 / 120
HELD = ("accelerate", "brake_reverse", "left", "right", "handbrake")
ACTION_NAMES = ("shift_up", "shift_down", "camera", "garage", "job", "interact", "weather", "save", "load", "quit")
LANDMARKS = {"garage": "Garage", "service": "Service", "depot": "Depot", "station": "Taxi Stand", "overlook": "Overlook"}
ASSET_IDS = ("mizunagi_130", "akebara_160", "yunagi_wagon", "kisaribi_s", "kitashio_l")
ASSET_DIR = HERE / "assets" / "third_party"
# Filename, overall length in metres, nose heading after the Y-up conversion.
CAR_MODELS = (
    ("ivofficial_toyota_ae86.glb", 4.25, 180),
    ("cars/ivofficial_mazda_rx7.glb", 4.31, 180),
    ("cars/ggbot_psx/Car.obj", 4.55, 180),
    ("cars/sport.glb", 4.18, 0),
    ("cars/ggbot_psx/Car5.obj", 4.70, 180),
)


class Shiosaki(ShowBase):
    def __init__(self):
        super().__init__()
        self.disableMouse()
        self.camLens.set_fov(73)
        self.camLens.set_near_far(.12, 620)
        self.world = World(self.render, self.loader)
        self.surface_effects = SurfaceEffects(self.render)
        font_path = Path("C:/Windows/Fonts/segoeui.ttf")
        panda_font = "/c/Windows/Fonts/segoeui.ttf"
        self.ui_font = self.loader.loadFont(panda_font) if font_path.is_file() else None
        self.profile = Profile()
        self.car = Vehicle(CARS[0], *LOCATIONS["garage"])
        self.car_assets = self.render.attach_new_node("car asset templates")
        self.car_assets.hide()
        self.car_templates = tuple(self.prepare_car(i) for i in range(len(CARS)))
        self.player = self.asset_model(self.profile.car)
        self.traffic = [self.asset_model((i + 1) % len(CARS)) for i in range(len(CARS))]
        self.traffic_pos = []
        self.rival = self.asset_model(3)
        self.rival.hide()
        self.beacon = peak(self.render, "target", (0, 0, 5), (1.1, 1.1, 2.4), (.98, .83, .20, 1))
        self.beacon.set_light_off()
        self.beacon.hide()
        for key, name in LANDMARKS.items():
            label = TextNode(name)
            label.set_text(name)
            label.set_align(TextNode.A_center)
            node = self.render.attach_new_node(label)
            node.set_pos(*LOCATIONS[key], 4.5)
            node.set_scale(1.75)
            node.set_billboard_point_eye()
            node.set_light_off()
            if self.ui_font:
                label.set_font(self.ui_font)

        ambient, sun = AmbientLight("sky"), DirectionalLight("sun")
        self.ambient = self.render.attach_new_node(ambient)
        self.sun = self.render.attach_new_node(sun)
        self.render.set_light(self.ambient)
        self.render.set_light(self.sun)
        self.local_lights = self.make_local_lights()
        self.headlights = self.make_headlights()
        self.road_materials = {}
        for wet, specular, shininess in ((False, (.08, .09, .10, 1), 12), (True, (.42, .48, .55, 1), 58)):
            material = Material()
            material.set_specular(specular)
            material.set_shininess(shininess)
            self.road_materials[wet] = material
        self.fog = Fog("sea haze")
        self.render.set_fog(self.fog)
        self.rain = self.make_rain()
        self.hour, self.raining, self.weather_steps = 16.0, False, 0

        self.first_person = False
        self.camera_reset = True
        self.job_choice, self.active_job, self.job_target = 0, None, 0
        self.job_start, self.rival_done, self.rival_pos = 0, False, None
        self.garage_choice = None
        self.elapsed = self.accumulator = 0.0
        self.message, self.message_until = "Welcome to Shiosaki Bay, 1986.", 4
        self.held = dict.fromkeys(HELD, False)
        self.keys = self.bind_controls()
        self.hud = OnscreenText(pos=(.035, -.065), parent=self.a2dTopLeft, scale=.045,
                                align=TextNode.A_left, fg=(1, .95, .82, 1), shadow=(0, 0, 0, 1), mayChange=True)
        self.controls_text = OnscreenText(pos=(.035, .105), parent=self.a2dBottomLeft, scale=.039,
                                 align=TextNode.A_left, fg=(.88, .95, 1, 1), shadow=(0, 0, 0, 1), mayChange=True)
        self.hud_panel = DirectFrame(parent=self.a2dTopLeft, pos=(.02, 0, -.02),
                                     frameSize=(0, .67, -.32, 0), frameColor=(.025, .045, .065, .88))
        self.task_panel = DirectFrame(parent=self.a2dTopRight, pos=(-.02, 0, -.02),
                                      frameSize=(-.68, 0, -.29, 0), frameColor=(.025, .045, .065, .88))
        self.task_text = OnscreenText(parent=self.a2dTopRight, pos=(-.06, -.07), scale=.038,
                                      align=TextNode.A_left, fg=(1, .88, .48, 1),
                                      shadow=(0, 0, 0, 1), mayChange=True)
        for text in (self.hud, self.controls_text, self.task_text):
            if self.ui_font:
                text.setFont(self.ui_font)
        self.controls_panel = DirectFrame(parent=self.a2dBottomLeft, pos=(.02, 0, .02),
                                          frameSize=(0, .88, 0, .19), frameColor=(.025, .045, .065, .82))
        self.hud_panel.set_bin("fixed", 0)
        self.task_panel.set_bin("fixed", 0)
        self.controls_panel.set_bin("fixed", 0)
        self.taskMgr.add(self.update, "drive")

    def starter_model(self):
        model = self.loader.loadModel(Filename.from_os_specific(str(ASSET_DIR / CAR_MODELS[0][0])))
        palette = self.loader.loadTexture(Filename.from_os_specific(str(ASSET_DIR / "ivofficial_ae86_palette.png")))
        # Assimp presents the original glTF as Y-up and drops its embedded PNG.
        palette.set_minfilter(Texture.FT_nearest)
        palette.set_magfilter(Texture.FT_nearest)
        model.set_texture(palette, 1)
        camera = model.find("**/Camera")
        if not camera.is_empty():
            camera.remove_node()
        root = self.car_assets.attach_new_node(ASSET_IDS[0])
        model.reparent_to(root)
        # Turn the nose toward game forward (+Y); the source nose points toward -Y after the up-axis fix.
        model.set_hpr(180, 90, 0)
        scale = 2.40 / 10.513
        model.set_scale(scale)
        model.set_pos(.256 * scale, -.216 * scale, .172 * scale + .016)
        return root

    def prepare_car(self, variant):
        if variant == 0:
            return self.starter_model()
        path, length, heading = CAR_MODELS[variant]
        root = self.car_assets.attach_new_node(ASSET_IDS[variant])
        model = self.loader.loadModel(Filename.from_os_specific(str(ASSET_DIR / path)))
        model.reparent_to(root)
        model.set_hpr(heading, 90, 0)
        low, high = model.get_tight_bounds(root)
        scale = length / (high.y - low.y)
        model.set_scale(scale)
        model.set_pos(-(high.x + low.x) * scale / 2, -(high.y + low.y) * scale / 2, .016 - low.z * scale)
        for texture in model.find_all_textures():
            texture.set_magfilter(Texture.FT_nearest)
        return root

    def asset_model(self, variant):
        """Copy the same prepared variant for every gameplay role."""
        return self.car_templates[variant].copy_to(self.render)

    def make_rain(self):
        rain = self.render.attach_new_node("rain")
        rain.set_transparency(TransparencyAttrib.M_alpha)
        rain.set_light_off()
        self.rain_drops = []
        for x, y, z, length, speed in generate_drops():
            lines = LineSegs("drop")
            lines.set_color(.48, .68, .84, .34)
            lines.move_to(x, y, z)
            lines.draw_to(x + .10, y, z + length)
            node = rain.attach_new_node(lines.create())
            self.rain_drops.append((node, z, speed))
        return rain

    def update_rain(self, dt):
        for node, start_z, speed in self.rain_drops:
            node.set_z((start_z - self.elapsed * speed) % 18 - 1)

    def make_local_lights(self):
        lights = []
        for index, (x, y) in enumerate((( -77.2, -43), (-77.2, 14), (-77.2, 63),
                                         ( -7.2, -43), (-7.2, 14), (-7.2, 63),
                                         ( 77.8, -43), (77.8, 14), (77.8, 63))):
            light = PointLight(f"street lamp {index}")
            light.set_color((1.0, .48, .18, 1))
            light.set_attenuation((1, 0, .018))
            node = self.render.attach_new_node(light)
            node.set_pos(x, y, 4.5)
            self.render.set_light(node)
            lights.append(node)
        return lights

    def make_headlights(self):
        result = []
        for index, offset in enumerate((-.65, .65)):
            light = PointLight(f"headlight {index}")
            light.set_color((.72, .86, 1.0, 1))
            light.set_attenuation((1, 0, .045))
            node = self.render.attach_new_node(light)
            node.set_pos(offset, 1.15, .55)
            self.render.set_light(node)
            result.append(node)
        return result

    def bind_controls(self):
        keys = json.loads((HERE / "keymap.json").read_text(encoding="utf-8-sig"))
        actions = HELD + ACTION_NAMES
        if not isinstance(keys, dict) or set(keys) != set(actions) or any(
            not isinstance(key, str) or not key or key.endswith("-up") for key in keys.values()
        ) or len(set(keys.values())) != len(actions):
            raise ValueError("keymap.json must assign a unique Panda3D key name to every action")
        for action in HELD:
            self.accept(keys[action], self.set_held, [action, True])
            self.accept(keys[action] + "-up", self.set_held, [action, False])
        callbacks = (
            lambda: self.shift(1), lambda: self.shift(-1), self.switch_camera, self.garage,
            self.next_job, self.interact, self.switch_weather, self.save, self.load, self.userExit,
        )
        for action, callback in zip(ACTION_NAMES, callbacks):
            self.accept(keys[action], callback)
        return keys

    def set_held(self, action, pressed):
        self.held[action] = pressed

    def tell(self, text):
        self.message, self.message_until = text, self.elapsed + 4

    def distance_to(self, destination):
        x, y = LOCATIONS[destination] if isinstance(destination, str) else destination
        return hypot(x - self.car.x, y - self.car.y)

    def shift(self, direction):
        if self.garage_choice is None:
            self.car.shift(direction)
        else:
            self.garage_choice = (self.garage_choice + direction) % len(CARS)

    def switch_camera(self):
        self.first_person = not self.first_person
        self.camera_reset = True

    def switch_weather(self):
        self.raining = not self.raining

    def garage(self):
        if self.garage_choice is not None:
            self.garage_choice = None
        elif self.distance_to("garage") <= 8 and self.car.speed < .7 and self.active_job is None:
            self.garage_choice = self.profile.car
        else:
            self.tell("Stop at the Garage with no active job.")

    def next_job(self):
        if self.active_job is None and self.garage_choice is None:
            self.job_choice = (self.job_choice + 1) % len(JOBS)
            self.tell(f"Selected: {JOBS[self.job_choice].title}")

    def select_car(self):
        previous = self.car
        self.profile.car = self.garage_choice
        self.garage_choice = None
        self.car = Vehicle(CARS[self.profile.car], previous.x, previous.y, previous.heading, damage=previous.damage)
        self.player.remove_node()
        self.player = self.asset_model(self.profile.car)
        self.tell(f"Selected: {self.car.spec.name}")

    def interact(self):
        if self.garage_choice is not None:
            self.select_car()
            return
        if self.car.speed >= .7:
            self.tell("Stop to interact.")
            return
        job = JOBS[self.job_choice]
        if self.active_job is None and self.distance_to(job.origin) < 9:
            self.active_job, self.job_target, self.job_start = job, 0, self.elapsed
            self.rival_done = False
            self.tell(f"{job.title} started. Follow the gold marker.")
        elif self.distance_to("service") < 9 and self.car.damage > 0:
            cost = 60
            if self.profile.money < cost:
                self.tell(f"Repairs cost {cost} credits.")
                return
            self.profile.money -= cost
            self.car.damage = 0
            self.tell(f"Repaired for {cost} credits.")
        else:
            self.tell("Use the gold marker to start a job or visit Service to repair damage.")

    def save(self):
        try:
            write_save(SAVE_FILE, self.profile, self.car, self.hour, self.raining)
        except (ValueError, OSError) as error:
            self.tell(f"Save failed: {error}")
        else:
            self.tell("Saved profile and position.")

    def load(self):
        try:
            profile, data = read_save(SAVE_FILE, BOUNDS)
        except (ValueError, OSError) as error:
            self.tell(f"Load failed: {error}")
            return
        self.profile = profile
        self.car = Vehicle(CARS[profile.car], data["x"], data["y"], data["heading"], damage=data["damage"])
        self.hour, self.raining = data["hour"], data["raining"]
        self.player.remove_node()
        self.player = self.asset_model(profile.car)
        self.active_job = self.garage_choice = None
        self.rival_pos = None
        self.camera_reset = True
        self.tell("Loaded. Any active job was canceled.")

    def drive_step(self, dt):
        car = self.car
        accelerating = self.held["accelerate"]
        braking = self.held["brake_reverse"]
        # 120 Hz physics plus bounded micro-sweeps prevents tunnelling at road speed.
        steps = max(1, ceil(dt / STEP), ceil(dt * car.speed / .35))
        sub_dt = dt / steps
        for _ in range(steps):
            grip = (1 if World.on_road(car.x, car.y) else .56) * (.66 if self.raining else 1)
            forward = -car.vx * sin(car.heading) + car.vy * cos(car.heading)
            reversing = braking and not accelerating and (car.speed <= .2 or forward < -.6 * car.speed)
            car.step(sub_dt, accelerating or reversing, braking and not reversing,
                     self.held["left"] - self.held["right"], self.held["handbrake"], grip, reversing)
            car.heading = remainder(car.heading, 2 * pi)
            self.resolve_contacts()

    def resolve_contacts(self):
        car = self.car
        min_x, max_x, min_y, max_y = BOUNDS
        radius = hypot(car.width * .48, car.length * .46)

        def separate(nx, ny, depth):
            car.x += nx * (depth + .001)
            car.y += ny * (depth + .001)
            car.contact(nx, ny)

        for x, y, heading in self.traffic_pos + ([self.rival_pos] if self.rival_pos else []):
            dx, dy = car.x - x, car.y - y
            distance = hypot(dx, dy)
            if distance < 2.35:
                nx, ny = ((dx / distance, dy / distance) if distance > .01 else
                          (sin(heading), -cos(heading)))
                separate(nx, ny, 2.35 - distance)
        for _ in range(3):
            hit = False
            for bounds in self.world.obstacles:
                x1, x2, y1, y2 = bounds
                if x1 - radius < car.x < x2 + radius and y1 - radius < car.y < y2 + radius:
                    contact = car.obstacle_contact(bounds)
                    if contact:
                        separate(*contact)
                        hit = True
            xs, ys = zip(*car.footprint())
            for nx, ny, depth in ((1, 0, min_x - min(xs)), (-1, 0, max(xs) - max_x),
                                  (0, 1, min_y - min(ys)), (0, -1, max(ys) - max_y)):
                if depth > 0:
                    separate(nx, ny, depth)
                    hit = True
            if not hit:
                break

    def update_traffic(self):
        self.traffic_pos.clear()
        for index, node in enumerate(self.traffic):
            x, y, heading, _ = follow(ROAD_ROUTE, self.elapsed * 7.5 + index * 120 + 65, loop=True)
            node.set_pos(x, y, 0)
            node.set_h(heading)
            self.traffic_pos.append((x, y, heading))
        self.rival_pos = None
        if self.active_job is JOBS[2]:
            x, y, heading, self.rival_done = follow(RACE_ROUTE, (self.elapsed - self.job_start) * RIVAL_SPEED)
            self.rival.set_pos(x, y, 0)
            self.rival.set_h(heading)
            self.rival.show()
            if self.elapsed - self.job_start > 2 and not self.rival_done:
                self.rival_pos = (x, y, heading)
        else:
            self.rival.hide()

    def update_job(self):
        job = self.active_job
        destination = JOBS[self.job_choice].origin if job is None else job.targets[self.job_target]
        x, y = LOCATIONS[destination] if isinstance(destination, str) else destination
        self.beacon.set_pos(x, y, 4.9 + sin(self.elapsed * 3) * .35)
        self.beacon.set_h(self.elapsed * 55)
        self.beacon.show()
        if job is None or self.distance_to(destination) >= (10 if job is JOBS[2] else 8):
            return
        if job is not JOBS[2] and self.car.speed >= 2:
            return
        self.job_target += 1
        if self.job_target < len(job.targets):
            return
        self.active_job = None
        if job is JOBS[2] and self.rival_done:
            self.tell("Rival won. Return to the Depot to retry.")
        else:
            self.profile.money += job.reward
            self.profile.reputation += job.reputation
            self.tell(f"{job.title} complete: +{job.reward} credits, +{job.reputation} rep.")

    def update_view(self, dt):
        car = self.car
        self.player.set_pos(car.x, car.y, 0)
        self.player.set_h(degrees(car.heading))
        for node in self.headlights:
            node.reparent_to(self.player)
        self.headlights[0].set_pos(-.65, 1.15, .55)
        self.headlights[1].set_pos(.65, 1.15, .55)
        if self.first_person:
            self.player.hide()
        else:
            self.player.show()
        direction = Vec3(-sin(car.heading), cos(car.heading), 0)
        target = Vec3(car.x, car.y, 1.45)
        wanted = target + direction * .30 if self.first_person else target - direction * 7.6 + Vec3(0, 0, 3.2)
        fraction = 1 if self.first_person or self.camera_reset else min(1, dt * 7)
        self.camera.set_pos(self.camera.get_pos() + (wanted - self.camera.get_pos()) * fraction)
        self.camera.look_at(target + direction * (30 if self.first_person else 4))
        self.camera_reset = False

        daylight = clamp(.13 + .98 * cos((self.hour - 12) * pi / 12), .11, 1)
        brightness = daylight * (.72 if self.raining else 1)
        self.ambient.node().set_color((.17 + .53 * brightness, .22 + .48 * brightness, .31 + .39 * brightness, 1))
        self.sun.node().set_color((brightness * .68, brightness * .50, brightness * .36, 1))
        self.sun.set_hpr((self.hour - 12) * 11, -15 - daylight * 60, 0)
        night = 1 - daylight
        lamp_strength = .12 + .88 * night
        for node in self.local_lights:
            node.node().set_color((lamp_strength, .42 * lamp_strength, .14 * lamp_strength, 1))
        self.world.set_fixture_lighting(lamp_strength)
        for node in self.headlights:
            node.node().set_color((.35 + .65 * night, .48 + .52 * night, 1, 1))
        wet = .88 if self.raining else 1.0
        self.world.road_surface.set_color_scale(wet, wet, min(1, wet + .08), 1)
        self.world.road_surface.set_material(self.road_materials[self.raining], 1)
        self.world.set_raining(self.raining)
        sky = (.065 + .45 * brightness, .08 + .58 * brightness, .18 + .59 * brightness)
        self.fog.set_color(*sky)
        self.fog.set_linear_range(45 if self.raining else 130, 190 if self.raining else 560)
        self.setBackgroundColor(*sky)
        if dt > 0 and car.speed > 4 and self.garage_choice is None and (self.held["handbrake"] or self.held["accelerate"]):
            kind = self.surface_effects.surface(self.raining, World.on_road(car.x, car.y))
            for side in (-.87, .87):
                x = car.x - 1.65 * direction.x + side * direction.y
                y = car.y - 1.65 * direction.y - side * direction.x
                self.surface_effects.emit(x, y, .12, degrees(car.heading), kind)
        self.surface_effects.update(dt)
        if self.raining:
            self.rain.show()
            self.rain.set_pos(car.x, car.y, 0)
            self.update_rain(dt)
        else:
            self.rain.hide()

    def update_hud(self):
        car, keys = self.car, self.keys
        gear = "R" if car.vx * -sin(car.heading) + car.vy * cos(car.heading) < -.15 else str(car.gear)
        minute = int(self.hour * 60)
        weather = "Дождь" if self.raining else "Сухо"
        job = JOBS[self.job_choice]
        if self.active_job:
            status = f"{job.title}: точка {self.job_target + 1}/{len(job.targets)}"
        else:
            status = f"{job.title} → {LANDMARKS[job.origin]} ({self.distance_to(job.origin):.0f} м)"
        if self.active_job:
            status += f" ({self.distance_to(job.targets[self.job_target]):.0f} м)"
        if self.garage_choice is not None:
            selected = CARS[self.garage_choice]
            transmission = "automatic" if selected.automatic else "manual"
            status = f"ГАРАЖ {self.garage_choice + 1}/{len(CARS)}: {selected.name}\n{selected.drive} · {transmission}"
        message = self.message if self.elapsed < self.message_until else ""
        self.hud.setText(f"SHIOSAKI DRIVE · 1986\n{car.speed * 3.6:03.0f} км/ч   передача {gear}\n"
                         f"Состояние: {car.damage:.0f}% повреждений\n"
                         f"{minute // 60:02d}:{minute % 60:02d} · {weather} · {self.profile.money} кр · репутация {self.profile.reputation}")
        self.controls_text.setText(f"{keys['accelerate']}/{keys['brake_reverse']}/{keys['left']}/{keys['right']} ехать   "
                           f"{keys['handbrake']} ручник   {keys['shift_down']}/{keys['shift_up']} передача\n"
                           f"{keys['camera']} камера   {keys['garage']} гараж   {keys['job']} задания   {keys['interact']} действие   "
                           f"{keys['weather']} погода   {keys['save']}/{keys['load']} сохранить/загрузить")
        self.task_text.setText(status + (f"\n\n{message}" if message else ""))

    def update(self, task):
        dt = min(ClockObject.get_global_clock().get_dt(), .1)
        self.elapsed += dt
        self.hour = (self.hour + dt / 28) % 24
        if int(self.elapsed / 85) > self.weather_steps:
            self.weather_steps = int(self.elapsed / 85)
            self.switch_weather()
        self.update_traffic()
        self.accumulator += dt
        while self.accumulator >= STEP:
            if self.garage_choice is None:
                self.drive_step(STEP)
            self.accumulator -= STEP
        self.update_job()
        self.update_view(dt)
        self.update_hud()
        return task.cont


def main():
    smoke = "--smoke" in sys.argv[1:]
    loadPrcFileData("Shiosaki", "window-title Shiosaki Drive\nwin-size 1280 720\nsync-video true\naudio-library-name null")
    if smoke:
        loadPrcFileData("Smoke", "window-type offscreen")
    app = Shiosaki()
    if smoke:
        for _ in range(3):
            app.taskMgr.step()
        app.destroy()
        print("Panda3D offscreen smoke: 3 frames")
    else:
        app.run()


if __name__ == "__main__":
    main()
