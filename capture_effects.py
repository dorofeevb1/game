"""Capture the real drive task's effects and verify them against a control frame."""

import sys
from pathlib import Path

from panda3d.core import ClockObject, Filename, PNMImage, loadPrcFileData

from driving import CARS, Vehicle
from main import Shiosaki
from world import World


def screenshot(app):
    app.graphicsEngine.render_frame()
    image = PNMImage()
    assert app.win.get_screenshot(image)
    return image


def capture(output):
    loadPrcFileData("Effects capture", "window-type offscreen\nwin-size 960 540\naudio-library-name null")
    app = Shiosaki()
    clock = ClockObject.get_global_clock()
    mode, dt = clock.get_mode(), clock.get_dt()
    try:
        clock.set_mode(ClockObject.M_non_real_time)
        clock.set_dt(1 / 60)
        output.mkdir(parents=True, exist_ok=True)
        for kind, x, rain in (("smoke", 0, False), ("dust", 10, False), ("spray", 0, True)):
            app.messenger.send(app.keys["handbrake"] + "-up")
            for _ in range(25):
                app.taskMgr.step()
            app.car = Vehicle(CARS[0], x, -50, vy=14)
            app.camera_reset = True
            app.raining = rain
            app.messenger.send(app.keys["handbrake"])
            for _ in range(16):
                app.taskMgr.step()
            assert app.car.speed > 4 and World.on_road(app.car.x, app.car.y) == (kind != "dust")

            image = screenshot(app)
            app.surface_effects.root.hide()
            reference = screenshot(app)
            app.surface_effects.root.show()
            changed = sum((image.get_xel(x, y) - reference.get_xel(x, y)).length() > .025
                          for y in range(image.get_y_size()) for x in range(image.get_x_size()))
            assert changed > 30, (kind, changed)
            path = output / f"effects-{kind}.png"
            assert image.write(Filename.from_os_specific(str(path.resolve())))
            print(f"{path}: {changed} pixels differ from the same frame with effects hidden")
    finally:
        app.destroy()
        clock.set_dt(dt)
        clock.set_mode(mode)


if __name__ == "__main__":
    capture(Path(sys.argv[1] if len(sys.argv) > 1 else "evidence"))
