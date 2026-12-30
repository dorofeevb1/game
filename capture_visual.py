"""Capture comparable in-engine day, dry-night, and wet-night chase frames."""

import sys
from pathlib import Path

from panda3d.core import Filename, PNMImage, loadPrcFileData

import main


def mean_luminance(image):
    total = 0.0
    for y in range(image.get_y_size()):
        for x in range(image.get_x_size()):
            total += .2126 * image.get_red(x, y) + .7152 * image.get_green(x, y) + .0722 * image.get_blue(x, y)
    return total / (image.get_x_size() * image.get_y_size())


def capture(output):
    loadPrcFileData("Visual comparison", "window-type offscreen\nwin-size 1920 1080\naudio-library-name null")
    app = main.Shiosaki()
    try:
        output.mkdir(parents=True, exist_ok=True)
        app.car.x, app.car.y, app.car.heading = -2.9, -18, 0
        app.camera.set_pos(-2.9, -27, 4.6)
        app.camera.look_at(-2.9, -15.0, 1.65)
        app.controls_text.hide()
        for name, hour, raining in (("visual-day-dry", 16.0, False),
                                    ("visual-night-dry", 22.0, False),
                                    ("visual-night-wet", 22.0, True)):
            app.hour, app.raining = hour, raining
            app.update_view(main.STEP)
            for _ in range(3):
                app.graphicsEngine.render_frame()
            image = PNMImage()
            assert app.win.get_screenshot(image)
            path = output / f"{name}.png"
            assert image.write(Filename.from_os_specific(str(path.resolve())))
            print(f"{name}: {path} mean_luminance={mean_luminance(image):.4f}")
        app.raining = True
        for index, (x, y, heading) in enumerate(((-2.9, -18, 0), (3.0, -11, .12), (7.5, 2, .28))):
            app.car.x, app.car.y, app.car.heading = x, y, heading
            app.camera_reset = True
            app.update_view(main.STEP)
            for _ in range(3):
                app.graphicsEngine.render_frame()
            image = PNMImage()
            assert app.win.get_screenshot(image)
            path = output / f"visual-wet-motion-{index}.png"
            assert image.write(Filename.from_os_specific(str(path.resolve())))
            print(f"visual-wet-motion-{index}: {path} mean_luminance={mean_luminance(image):.4f}")
    finally:
        app.destroy()


if __name__ == "__main__":
    capture(Path(sys.argv[1] if len(sys.argv) > 1 else "evidence"))
