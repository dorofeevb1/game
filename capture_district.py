"""Exercise the shared car loader and capture a Panda3D district/garage gallery offscreen."""

import sys
from itertools import pairwise
from math import hypot
from pathlib import Path
from tempfile import TemporaryDirectory

from panda3d.core import Filename, PNMImage, loadPrcFileData

import main
from driving import CARS
from progress import JOBS, RACE_ROUTE, read_save
from world import LOCATIONS, ROAD_ROUTE, World


def frame(app, path):
    for _ in range(2):
        app.graphicsEngine.render_frame()
    assert app.win.save_screenshot(Filename.from_os_specific(str(path.resolve()))), path


def check_gameplay(app):
    assert tuple(model.get_name() for model in app.traffic) == main.ASSET_IDS[1:] + main.ASSET_IDS[:1]
    assert app.rival.get_name() == main.ASSET_IDS[3]
    app.active_job = JOBS[2]
    app.update_traffic()
    assert not app.rival.is_hidden()
    app.active_job = None
    app.update_traffic()
    assert app.rival.is_hidden()
    original_save = main.SAVE_FILE
    with TemporaryDirectory() as directory:
        main.SAVE_FILE = Path(directory) / "save.json"
        try:
            for index, asset_id in enumerate(main.ASSET_IDS):
                app.garage()
                app.shift(index - app.profile.car)
                app.interact()
                assert app.profile.car == index and app.player.get_name() == asset_id
                app.save()
                assert read_save(main.SAVE_FILE, main.BOUNDS)[0].car == index
                app.profile.car = (index + 1) % len(CARS)
                app.load()
                assert app.profile.car == index and app.player.get_name() == asset_id
                low, high = app.player.get_tight_bounds(app.player)
                assert abs((high.y - low.y) - main.CAR_MODELS[index][1]) < .2 and 0 < low.z < .04
                if asset_id == "akebara_160":
                    front = app.player.find("**/FL_WHEEL").get_pos(app.player)
                    rear = app.player.find("**/RL_WHEEL").get_pos(app.player)
                    assert front.y > 0 > rear.y, (front, rear)
                    assert any(texture.get_x_size() == 256 for texture in app.player.find_all_textures())
        finally:
            main.SAVE_FILE = original_save
    points = list(LOCATIONS.values())
    for route in (ROAD_ROUTE + (ROAD_ROUTE[0],), RACE_ROUTE):
        for (x, y), (a, b) in pairwise(route):
            steps = round(hypot(a - x, b - y))
            points.extend((x + i / steps * (a - x), y + i / steps * (b - y)) for i in range(steps + 1))
    for x, y in points:
        assert World.on_road(x, y), (x, y)
        assert not any(a - 1 < x < b + 1 and c - 1 < y < d + 1 for a, b, c, d in app.world.obstacles)


def capture(output):
    loadPrcFileData("District capture", "window-type offscreen\nwin-size 1280 720\naudio-library-name null")
    app = main.Shiosaki()
    try:
        output.mkdir(parents=True, exist_ok=True)
        check_gameplay(app)
        app.garage_choice = 0
        app.select_car()
        app.car.x, app.car.y = -2.9, -18
        app.update_view(main.STEP)
        app.update_hud()
        app.controls_text.hide()
        app.camera.set_pos(-2.9, -27, 4.6)
        app.camera.look_at(-2.9, -15.0, 1.65)
        frame(app, output / "district-chase.png")
        app.aspect2d.hide()
        app.camera.set_pos(37, -71, 27)
        app.camera.look_at(4, -10, 4)
        frame(app, output / "district-overview.png")
        app.camera.set_pos(7, 37, 3.8)
        app.camera.look_at(17, 47, 1.9)
        frame(app, output / "district-station.png")

        # Compose a contact sheet from real in-engine front-quarter and rear-quarter frames.
        app.camLens.set_fov(36)
        gallery = PNMImage(5 * 320, 2 * 180)
        for index in range(len(CARS)):
            app.garage_choice = index
            app.select_car()
            app.car.x, app.car.y = 3.1, -28
            app.update_view(main.STEP)
            for row, y_offset in enumerate((5.5, -5.5)):
                app.camera.set_pos(7.5, app.car.y + y_offset, 2.45)
                app.camera.look_at(app.car.x, app.car.y, .6)
                if main.ASSET_IDS[index] == "akebara_160" and row == 0:
                    frame(app, output / "akebara-rx7.png")
                for _ in range(2):
                    app.graphicsEngine.render_frame()
                screenshot = PNMImage()
                assert app.win.get_screenshot(screenshot)
                tile = PNMImage(320, 180)
                tile.quick_filter_from(screenshot)
                gallery.copy_sub_image(tile, index * 320, row * 180)
        assert gallery.write(Filename.from_os_specific(str((output / "car-gallery.png").resolve())))
        print("Panda3D: 5 garage/save models, 5 traffic models, rival, routes, RX-7 orientation and 5 PNG captures")
    finally:
        app.destroy()


if __name__ == "__main__":
    capture(Path(sys.argv[1]))
