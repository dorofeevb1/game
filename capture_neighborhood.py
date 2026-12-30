"""Capture the same station–junction–shrine route in three weather states, offscreen."""

import sys
from math import pi
from pathlib import Path

from panda3d.core import Filename, PNMImage, loadPrcFileData

import main

ROUTE = (
    ("station", (-2.9, 43), 0, (-9, 32, 4.7), (9, 48, 1.65)),
    ("junction", (112, 78), -pi / 2, (102, 74, 4.9), (126, 84, 1.4)),
    ("lane", (122.0, 94), 0, (123.5, 85.5, 3.9), (122, 105, 1.4)),
)


def capture(output):
    loadPrcFileData("Neighborhood", "window-type offscreen\nwin-size 1280 720\naudio-library-name null")
    output.mkdir(parents=True, exist_ok=True)
    app = main.Shiosaki()
    try:
        app.aspect2d.hide()
        for label in app.render.find_all_matches("**/+TextNode"):
            if label.node().get_text() in main.LANDMARKS.values():
                label.hide()
        app.elapsed = 17.4
        app.update_traffic()
        sheet = PNMImage(1440, 810)
        for row, (state, hour, raining) in enumerate((("day", 14.0, False), ("night", 22.0, False), ("rain", 15.0, True))):
            for col, (name, position, heading, eye, target) in enumerate(ROUTE):
                app.car.x, app.car.y = position
                app.car.heading = heading
                app.hour, app.raining = hour, raining
                app.update_view(main.STEP)
                app.camera.set_pos(*eye)
                app.camera.look_at(*target)
                for _ in range(3):
                    app.graphicsEngine.render_frame()
                image = PNMImage()
                assert app.win.get_screenshot(image)
                assert (image.get_x_size(), image.get_y_size()) == (1280, 720)
                path = output / f"neighborhood-{state}-{name}.png"
                assert image.write(Filename.from_os_specific(str(path.resolve())))
                tile = PNMImage(480, 270)
                tile.quick_filter_from(image)
                sheet.copy_sub_image(tile, col * 480, row * 270)
                print(f"1280x720 {path.name}")
        assert sheet.write(Filename.from_os_specific(str((output / "contact-sheet.png").resolve())))
    finally:
        app.destroy()


if __name__ == "__main__":
    capture(Path(sys.argv[1] if len(sys.argv) > 1 else "evidence/neighborhood"))
