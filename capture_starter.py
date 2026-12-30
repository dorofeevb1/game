"""Verify the starter asset in Panda3D and capture the live game scene offscreen."""

import sys
from pathlib import Path

from main import STEP, Filename, Shiosaki, loadPrcFileData


def capture(output):
    loadPrcFileData("Starter capture", "window-type offscreen\nwin-size 1280 720\naudio-library-name null")
    app = Shiosaki()
    try:
        assert not app.player.find("**/Car").is_empty(), "Starter GLB did not load"
        assert app.player.find_all_matches("**/Wheel*").get_num_paths() == 4
        assert app.player.find_texture("*ivofficial_ae86_palette*") is not None
        low, high = app.player.get_tight_bounds(app.player)
        dimensions = high - low
        assert 0 < low.z < .03 and 4.1 < dimensions.y < 4.4, (low, high)
        output.mkdir(parents=True, exist_ok=True)
        for _ in range(3):
            app.taskMgr.step()
        views = {
            "front-three-quarter": (4.4, 5.2, 2.45),
            "side": (6.2, 0, 1.65),
            "chase": None,
        }
        for name, offset in views.items():
            if offset is not None:
                app.camera.set_pos(app.car.x + offset[0], app.car.y + offset[1], offset[2])
                app.camera.look_at(app.car.x, app.car.y, .64)
                app.camLens.set_fov(56)
            else:
                app.held["accelerate"] = True
                for _ in range(round(2.6 / STEP)):
                    app.drive_step(STEP)
                app.held["accelerate"] = False
                assert app.car.speed > 5
                app.camLens.set_fov(73)
                app.camera_reset = True
                app.update_view(STEP)
                app.update_hud()
            for _ in range(2):
                app.graphicsEngine.render_frame()
            path = output / f"starter-{name}.png"
            assert app.win.save_screenshot(Filename.from_os_specific(str(path.resolve()))), path
            print(f"1280x720 {path}")
        print(f"Starter extents (metres): {dimensions}; chase at {app.car.speed * 3.6:.1f} km/h")
    finally:
        app.destroy()


if __name__ == "__main__":
    capture(Path(sys.argv[1]))
