"""Capture a fixed chase view in four lighting states without touching a save."""

import argparse
from pathlib import Path
from time import perf_counter

from panda3d.core import Filename, PNMImage, loadPrcFileData

from main import Shiosaki


def capture(output, width, height, benchmark):
    loadPrcFileData("Lighting capture", f"window-type offscreen\nwin-size {width} {height}\n"
                    "audio-library-name null\nsync-video false\nnotify-level warning")
    app = Shiosaki()
    try:
        output.mkdir(parents=True, exist_ok=True)
        app.car.x, app.car.y, app.car.heading, app.car.vy = 2.4, 25.0, 0, 11
        app.held["brake_reverse"] = True
        app.aspect2d.hide()
        for name, hour, raining in (("day", 13, False), ("sunset", 18.4, False),
                                    ("night", 22, False), ("rain", 22, True)):
            app.hour, app.raining = hour, raining
            for frame in range(60):
                app.elapsed = 12 + frame / 60
                app.update_traffic()
                app.update_view(1 / 60)
            for _ in range(4):
                app.graphicsEngine.render_frame()
            image = PNMImage()
            assert app.win.get_screenshot(image)
            assert (image.get_x_size(), image.get_y_size()) == (width, height)
            path = output / f"{name}-{width}x{height}.png"
            assert image.write(Filename.from_os_specific(str(path.resolve())))
            print(path, flush=True)
        if benchmark:
            start = perf_counter()
            for _ in range(benchmark):
                app.elapsed += 1 / 60
                app.update_traffic()
                app.update_view(1 / 60)
                app.graphicsEngine.render_frame()
            app.graphicsEngine.sync_frame()
            print(f"Offscreen rain {width}x{height}: {benchmark / (perf_counter() - start):.1f} fps",
                  flush=True)
    finally:
        app.destroy()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("width", type=int, choices=(1280, 1920))
    parser.add_argument("--benchmark", type=int, default=0, metavar="FRAMES")
    args = parser.parse_args()
    capture(args.output, args.width, args.width * 9 // 16, args.benchmark)
