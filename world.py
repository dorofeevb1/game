"""Shiosaki Bay: authored road layout and imported low-poly scenery."""

from itertools import pairwise
from math import cos, sin, tau
from pathlib import Path
from random import Random

from panda3d.core import (
    Filename,
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    Material,
    MaterialAttrib,
    PNMImage,
    PointLight,
    TextNode,
    Texture,
    Vec3,
)

from lighting import finish, light_pool, nearby_lights

BOUNDS = (-146, 146, -116, 121)
# Visual apron only. Driving collision remains BOUNDS; this keeps the camera from
# exposing a finite land slab at the playable perimeter.
BACKDROP_SIZE = 1400
ROAD_X, ROAD_Y = (-85, 0, 85), (-75, 0, 75)
ROAD_ROUTE = ((-82, 72), (-82, -72), (82, -72), (82, 72))
# North: hillside housing and shrine. South: fishing yard and beach access.
SIDE_ROADS = (("gravel", -123, -106, -75, 5.2), ("lane", 123, 75, 110, 5.8),
              ("lane", -123, 75, 111, 5.8), ("gravel", 123, -109, -75, 5.2))
LOCATIONS = {
    "garage": (4, -26), "service": (85, 31), "depot": (-85, 25),
    "station": (0, 46), "overlook": (85, 105), "finish": (-85, -98),
}
SCENERY = Path(__file__).resolve().parent / "assets" / "third_party"
ASPHALT = (.96, .97, .98, 1)
PAINT = (.82, .79, .69, 1)
CURB = (.58, .55, .50, 1)
SCENERY_TONES = {
    "mountain": ((.34, .48, .47, 1), (.42, .55, .54, 1), (.31, .45, .43, 1)),
    "nature/tree_oak": ((.36, .51, .28, 1), (.40, .31, .23, 1)),
    "nature/tree_pineDefaultA": ((.24, .42, .32, 1), (.37, .30, .23, 1)),
    "nature/plant_bush": ((.33, .47, .28, 1),),
    "nature/rock_smallA": ((.52, .53, .47, 1), (.40, .43, .39, 1)),
}


def mesh(parent, name, faces, color, tile=None):
    fmt = GeomVertexFormat.get_v3n3t2() if tile else GeomVertexFormat.get_v3n3()
    data = GeomVertexData(name, fmt, Geom.UH_static)
    vertices, normals = (GeomVertexWriter(data, column) for column in ("vertex", "normal"))
    uvs = GeomVertexWriter(data, "texcoord") if tile else None
    triangles = GeomTriangles(Geom.UH_static)
    row = 0
    for face in faces:
        a, b, c = map(Vec3, face[:3])
        normal = (b - a).cross(c - a)
        normal.normalize()
        for xyz in face:
            vertices.add_data3(*xyz)
            normals.add_data3(normal)
            if uvs is not None:
                uvs.add_data2(xyz[0] / tile, xyz[1] / tile)
        for i in range(1, len(face) - 1):
            triangles.add_vertices(row, row + i, row + i + 1)
        row += len(face)
    geometry = Geom(data)
    geometry.add_primitive(triangles)
    node = GeomNode(name)
    node.add_geom(geometry)
    model = parent.attach_new_node(node)
    model.set_color(*color)
    return model


def box(parent, name, xyz, size, color):
    x, y, z = (length / 2 for length in size)
    points = ((-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
              (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z))
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    model = mesh(parent, name, [tuple(points[i] for i in face) for face in faces], color)
    model.set_pos(*xyz)
    return model


def peak(parent, name, xyz, size, color):
    x, y, z = size
    a, b, c, d, top = (-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (x * .17, y * .21, z)
    model = mesh(parent, name, [(a, b, top), (b, c, top), (c, d, top), (d, a, top)], color)
    model.set_pos(*xyz)
    return model


def quad(x, y, width, depth, z):
    a, b = width / 2, depth / 2
    return ((x - a, y - b, z), (x + a, y - b, z), (x + a, y + b, z), (x - a, y + b, z))


def across_road(x, y, width, depth, z):
    return quad(y, x, depth, width, z)


def ground_grid(x1, y1, x2, y2, step, z):
    xs = (*range(x1, x2, step), x2)
    ys = (*range(y1, y2, step), y2)
    return [quad((a + b) / 2, (c + d) / 2, b - a, d - c, z)
            for a, b in pairwise(xs) for c, d in pairwise(ys)]


def near_side_road(x, y, pad_x=0, pad_y=0):
    return any(abs(x - lane) < width / 2 + pad_x and start - pad_y < y < end + pad_y
               for _, lane, start, end, width in SIDE_ROADS)


def open_spans(start, end, gaps):
    for low, high in sorted(gaps):
        if start < low < end:
            yield start, low
        start = max(start, high)
    if start < end:
        yield start, end


def surface_texture(name, colors):
    """Original, periodic aggregate in world space; no additional image asset."""
    rng = Random(name)
    image = PNMImage(96, 96)
    for j in range(96):
        for i in range(96):
            grain = rng.uniform(-.15, .15) + .015 * sin((2 * i + j) * tau / 96) + .012 * sin(j * tau / 32)
            image.set_xel(i, j, *(channel + grain for channel in colors))
    texture = Texture(name)
    texture.load(image)
    texture.set_minfilter(Texture.FT_linear_mipmap_linear)
    texture.set_anisotropic_degree(4)
    return texture


ASPHALT_FINISH = finish(.80, (.08, .08, .08))
WET_ASPHALT = finish(.26, (.28, .34, .41))
GRAVEL_FINISH = finish(.94, (.03, .025, .02))
CONCRETE_FINISH = finish(.69, (.10, .09, .08))


class World:
    def __init__(self, parent, loader):
        self.root = parent.attach_new_node("Shiosaki Bay")
        self.scenery = self.root.attach_new_node("static scenery")
        self.obstacles = []
        self.loader = loader
        self.models = {}
        self.road_surface = None
        self.lane_surfaces = {}
        self.fixture_lights = []
        self.active_fixtures = set()
        self.aggregate = surface_texture("packed aggregate", (.63, .59, .54))
        rng = Random(82)
        self.shoreline()
        self.roads()
        self.puddles = self.surface_water()
        self.set_raining(False)
        shops = ("commercial/building-e", "commercial/building-i", "commercial/building-n")
        homes = ("suburban/building-type-b", "suburban/building-type-h", "suburban/building-type-m")
        for x in (-123, -65, -44, -23, 23, 44, 65, 114, 134):
            for y in (-55, -20, 20, 56, 95):
                if (x, y) in ((23, -20), (23, 20), (65, 20), (23, 56), (114, 95), (134, 95)) or rng.random() < .18:
                    continue
                width, depth, height = rng.uniform(8, 14), rng.uniform(8, 15), rng.uniform(3.2, 9.5)
                variant = rng.randrange(4)
                if near_side_road(x, y, width / 2 + 2.2, depth / 2 + 2):
                    continue
                models = shops if y in (-20, 20, 56) else homes
                self.building(models[variant % 3], x, y, width, depth, height)
        for asset, x, y, height, heading in (
            ("industrial/building-f", 18, -26, 4.4, 90), ("industrial/building-a", 70, 31, 4.4, -90),
            ("industrial/building-f", -102, 25, 4.6, -90), ("station", 16, 46, 5.2, 90),
        ):
            self.building(asset, x, y, 12, 11, height, heading)
        for x in range(-220, 230, 55):
            ridge = self.prop("mountain", x, rng.uniform(210, 223), rng.uniform(31, 57),
                              rng.randrange(4) * 90, footprint=(132, 141), z=-9)
            ridge.set_color_scale(.77, .97, .94, 1)
        # Side and rear ridges close the horizon from chase and free-camera views.
        for x, y, heading in ((-220, -40, 90), (220, -15, -90), (-220, 105, 90), (220, 120, -90)):
            ridge = self.prop("mountain", x, y, rng.uniform(27, 44), heading,
                              footprint=(92, 116), z=-9)
            ridge.set_color_scale(.70, .90, .92, 1)
        for x, y, width, height in ((212, 103, 140, 27), (276, 64, 155, 32), (305, 22, 139, 23),
                                    (174, 195, 137, 38), (-202, -171, 148, 19), (218, -209, 146, 23)):
            self.prop("mountain", x, y, height, footprint=(width, 74), z=-12)
        for x in range(-143, 148, 8):
            self.prop("nature/tree_pineDefaultA", x, rng.uniform(123, 140), rng.uniform(5, 9))
        self.dress(rng)
        self.frontages()
        for model in self.models.values():
            model.remove_node()
        self.models.clear()
        self.scenery.flatten_strong()

    def ground(self, name, faces, color, tile=3):
        node = mesh(self.root, name, faces, color, tile=tile)
        node.set_texture(self.aggregate, 1)
        node.set_material(CONCRETE_FINISH if tile == 1.6 else GRAVEL_FINISH, 1)
        return node

    def shoreline(self):
        root = self.root
        shore = BACKDROP_SIZE // 2
        # Fog and point-light falloff interpolate per vertex on the fixed-function renderer.
        mesh(root, "bay", ground_grid(-shore, -shore, shore, shore, 24, -.30), (.21, .46, .52, 1))
        self.ground("grass", ground_grid(-187, -114, 187, 170, 8, -.021), (.58, .70, .52, 1), tile=5)
        # Each successive band blends toward the bay; one water plane supplies the whole horizon.
        coast = [(x, -124 + 1.8 * sin(x / 14) + .8 * sin(x / 5)) for x in range(-187, 188, 2)]
        for a, b, low, high, color in ((8, 24, -.09, -.019, (.88, .80, .64, 1)),
                                       (0, 8, -.31, -.09, (.65, .64, .50, 1))):
            faces = [((x, y + a, low), (u, v + a, low), (u, v + b, high), (x, y + b, high))
                     for (x, y), (u, v) in pairwise(coast)]
            self.ground("tidal sand", faces, color)
        rng = Random(4)
        for band, tone in ((-3, (.41, .62, .61, 1)), (-12, (.32, .55, .57, 1)), (-30, (.27, .49, .55, 1))):
            mesh(root, "broken swell", [quad(x, y + band, rng.uniform(2, 8), rng.uniform(.11, .26), -.295)
                                        for x, y in coast[::5] if rng.random() < .65], tone)

    def roads(self):
        texture = self.loader.loadTexture(Filename.from_os_specific(str(SCENERY / "asphalt_02_diff_1k.jpg")))
        texture.set_wrap_u(Texture.WM_repeat)
        texture.set_wrap_v(Texture.WM_repeat)
        texture.set_minfilter(Texture.FT_linear_mipmap_linear)
        texture.set_anisotropic_degree(8)
        north_south_spans = tuple(zip((-111, *(p + 6 for p in ROAD_Y)), (*(p - 6 for p in ROAD_Y), 111)))
        faces = [quad(x, (start + end) / 2, 12, end - start, .014)
                 for x in ROAD_X for start, end in north_south_spans]
        faces += [quad(0, y, 284, 12, .014) for y in ROAD_Y]
        self.road_surface = mesh(self.root, "tiled asphalt", faces, ASPHALT, tile=3)
        self.road_surface.set_texture(texture, 1)
        self.road_surface.set_shader_auto()
        stripes, worn, walks, curbs, gutters, grates = [], [], [], [], [], []
        rng = Random(11)
        for at, axes, crossings, limit, left in ((quad, ROAD_X, ROAD_Y, 111, 1),
                                                 (across_road, ROAD_Y, ROAD_X, 142, -1)):
            for axis in axes:
                for position in range(-limit + 3, limit - 2, 7):
                    if all(abs(position - cross) > 10 for cross in crossings):
                        for offset in (-1.1, 0, 1.1):
                            (stripes if rng.random() < .64 else worn).append(
                                at(axis, position + offset, .13, rng.uniform(.78, 1.06), .026))
                for side in (-1, 1):
                    gaps = [(p - 7.7, p + 7.7) for p in crossings]
                    if at is across_road:
                        gaps.extend((x - width / 2 - 1.2, x + width / 2 + 1.2)
                                    for _, x, start, end, width in SIDE_ROADS if (axis, side) in ((start, 1), (end, -1)))
                    for start, end in open_spans(-limit, limit, gaps):
                        middle, length = (start + end) / 2, end - start
                        worn.append(at(axis + side * 5.43, middle, .11, length, .027))
                        gutters.append(at(axis + side * 5.77, middle, .40, length, .023))
                        grates.extend(at(axis + side * 5.78, position, .35, .038, .034)
                                      for center in range(round(start + 4), round(end - 2), 14)
                                      for position in (center - .20, center - .10, center, center + .10, center + .20))
                        walks.append(at(axis + side * 6.85, middle, 1.65, length, .095))
                        curbs.append(at(axis + side * 6.08, middle, .17, length, .104))
                        outer = at(axis + side * 6.08, middle, .17, length, .016)
                        upper = curbs[-1]
                        curbs.extend((outer[i - 1], outer[i], upper[i], upper[i - 1]) for i in range(4))
                for cross in crossings:
                    for side in (-1, 1):
                        for offset in range(-4, 5):
                            stripe = at(axis + offset, cross + side * 7.5, .42, rng.uniform(1.75, 2), .028)
                            (worn if rng.random() < .23 else stripes).append(stripe)
                        # The stop bar is on the left of the approaching travel direction.
                        worn.append(at(axis + left * side * 2.7, cross + side * 9.45, 5.1, .22, .028))
        mesh(self.root, "road paint", stripes, PAINT)
        mesh(self.root, "worn paint", worn, (.58, .56, .49, 1))
        self.ground("sidewalks", walks, (.87, .84, .80, 1), tile=1.6)
        mesh(self.root, "curbs", curbs, CURB)
        mesh(self.root, "drain channels", gutters, (.35, .35, .32, 1))
        mesh(self.root, "drain slots", grates, (.18, .20, .20, 1))
        self.side_streets(rng)

    def side_streets(self, rng):
        shoulders, ruts, mouths, stops = [], [], [], []
        for kind, x, start, end, width in SIDE_ROADS:
            y, direction = (start, 1) if start > 0 else (end, -1)
            mouth, tip = y + direction * 5.98, end if direction > 0 else start
            start_s, end_s = sorted((mouth, tip))
            middle, length = (start_s + end_s) / 2, end_s - start_s
            shade = (.79, .65, .47, 1) if kind == "gravel" else (.60, .62, .59, 1)
            # At the mouth the flare overlaps the main asphalt by 2 cm, not the sidewalk.
            a, b = width / 2 + 1.05, width / 2
            flare = ((x - a, mouth, .017), (x + a, mouth, .017),
                     (x + b, mouth + direction * 3, .017), (x - b, mouth + direction * 3, .017))
            segments = sorted((mouth + direction * 3, tip))
            faces = [flare[::direction]]
            marks = [segments[0], *range(round(segments[0]) + 3, round(segments[1]) - 1, 3), segments[1]]
            faces.extend(quad(x, (a + b) / 2, width, b - a, .017) for a, b in pairwise(marks))
            self.lane_surfaces[x, direction] = self.ground(kind + " surface", faces, shade)
            for side in (-1, 1):
                shoulders.append(quad(x + side * (width / 2 + .56), middle + direction * 2, 1.1, length - 4, .014))
                for position in range(round(start_s + 4), round(end_s - 3), 4):
                    ruts.append(quad(x + side * 1.01 + rng.uniform(-.14, .14), position,
                                     rng.uniform(.24, .37), rng.uniform(1.5, 3.9), .020))
            for offset in (-2.0, -1.0, 0, 1.0, 2.0):
                if direction > 0:
                    mouths.append(quad(x + offset, y + 7.55, .43, .95, .025))
            stops.append(quad(x + direction * 1.32, y + direction * 9.85, 2.45, .16, .026))
        # Blend the outer ends of the asphalt into short gravel shoulders before the grass.
        for side in (-1, 1):
            for y in ROAD_Y:
                flare = ((side * 142, y - 6, .014), (side * 147, y - 3.8, .011),
                         (side * 147, y + 4.1, .011), (side * 142, y + 6, .014))
                shoulders.append(flare[::side])
        mesh(self.root, "lane crossings", mouths + stops, (.65, .62, .54, 1))
        self.ground("side street shoulders", shoulders, (.82, .75, .61, 1))
        self.ground("worn wheel ruts", ruts, (.53, .49, .41, 1), tile=1.8)

    def surface_water(self):
        rng = Random(53)
        node = self.root.attach_new_node("puddles and wet patches")
        self.wet_glints = []
        for x, y, width, length in ((-4.1, 38, .79, 3.3), (3.4, 57, 1.17, 3.1),
                                    (4.6, 69, .73, 2.4), (29, 70.7, 3.4, .82),
                                    (68, 78.9, 3.1, 1.13), (114, 70.8, 3.3, .81),
                                     (2.9, 35, .76, 2.45), (3.2, 41, .68, 3.2),
                                     (-3.9, -17, .9, 3.3), (-80.7, -58, .86, 2.7),
                                    (79.9, 34, .71, 2.3), (84.7, 98, 1.19, 3.4)):
            angle = rng.uniform(-12, 12)
            film = light_pool(node, x, y, .035, width * 1.25, length, angle)
            film.set_color(.06, .09, .13, .36)
            glint = light_pool(node, x + .08, y - .20, .036, width * .67, length * .82, angle)
            self.wet_glints.append(glint)
        for kind, x, start, end, width in SIDE_ROADS:
            for dx, y, length in ((-.95, (start + end) / 2, 1.8), (1.19, (start + 2 * end) / 3, 1.3)):
                patch = light_pool(node, x + dx, y, .032, width * .24, length)
                patch.set_color(*((.29, .20, .12, .66) if kind == "gravel" else (.30, .40, .46, .32)))
        return node

    def set_raining(self, raining, sky=(.44, .54, .62)):
        if raining:
            self.puddles.show()
            for glint in self.wet_glints:
                glint.set_color(*(channel * .58 + .28 for channel in sky), .48)
        else:
            self.puddles.hide()
        self.road_surface.set_color_scale(*((.73, .78, .85, 1) if raining else (1, 1, 1, 1)))
        self.road_surface.set_material(WET_ASPHALT if raining else ASPHALT_FINISH, 1)

    def set_fixture_lighting(self, x, y, strength, wet):
        nearest = nearby_lights([item[0] for item in self.fixture_lights], x, y)
        active = set(nearest) if strength > .08 else set()
        for i in self.active_fixtures - active:
            self.root.clear_light(self.fixture_lights[i][1])
        for i in active - self.active_fixtures:
            self.root.set_light(self.fixture_lights[i][1])
        self.active_fixtures = active
        for i, (_, light, bulb, pool, tint) in enumerate(self.fixture_lights):
            intensity = strength * nearest.get(i, 0)
            light.node().set_color(tuple(channel * 1.12 * intensity for channel in tint) + (1,))
            bulb.set_color(*(channel * (.40 + .60 * strength) for channel in tint), 1)
            pool.set_color(*tint, strength * (.42 + .28 * wet) * min(1, nearest.get(i, 0) * 2.4))
            pool.show() if intensity > .01 else pool.hide()

    def light_fixture(self, bulb, x, y, height, ground_x, tint):
        light = PointLight("limited fixture")
        light.set_attenuation((1, .14, .028))
        light.set_max_distance(16)
        fixture = self.root.attach_new_node(light)
        fixture.set_pos(x, y, height)
        pool = light_pool(self.root, ground_x, y, .037, 3.8, 6.7)
        bulb.set_light_off()
        self.fixture_lights.append(((x, y), fixture, bulb, pool, tint))

    def street_light(self, x, y, height, ground_x, z=0):
        self.prop("roads/light-curved", x, y, height, -90, z=z)
        # An inward-facing arm extends by one sixth of the model height.
        offset = height * .16
        bulb = box(self.root, "opal diffuser", (x + offset, y, z + height - .14),
                   (.30, .30, .08), (1, .72, .39, 1))
        self.light_fixture(bulb, x + offset, y, z + height - .25, ground_x, (1, .66, .32))

    def prop(self, asset, x, y, height, heading=0, footprint=None, z=0):
        if asset not in self.models:
            path = SCENERY / "town" / f"{asset}.glb"
            model = self.loader.loadModel(Filename.from_os_specific(str(path)))
            if path.with_suffix(".png").is_file():
                palette = self.loader.loadTexture(Filename.from_os_specific(str(path.with_suffix(".png"))))
                model.set_texture(palette, 1)
            if asset in SCENERY_TONES:
                for geometry in model.find_all_matches("**/+GeomNode"):
                    node = geometry.node()
                    for i, tone in enumerate(SCENERY_TONES[asset]):
                        if i >= node.get_num_geoms():
                            break
                        material = Material()
                        material.set_diffuse(tone)
                        material.set_ambient(tone)
                        attrib = MaterialAttrib.make(material)
                        node.set_geom_state(i, node.get_geom_state(i).set_attrib(attrib))
            for texture in model.find_all_textures():
                texture.set_magfilter(Texture.FT_nearest)
            self.models[asset] = model
        root = self.scenery.attach_new_node(asset)
        model = self.models[asset].copy_to(root)
        model.set_hpr(heading, 90, 0)
        low, high = model.get_tight_bounds(root)
        size = high - low
        scale = height / size.z
        sx, sy = (footprint[0] / size.x, footprint[1] / size.y) if footprint else (scale, scale)
        # A quarter turn swaps the source horizontal axes for the fitted footprint.
        model.set_scale(sy, scale, sx) if heading % 180 else model.set_scale(sx, scale, sy)
        model.set_pos(-(high.x + low.x) * sx / 2, -(high.y + low.y) * sy / 2, -low.z * scale)
        root.set_pos(x, y, z)
        return root

    def dress(self, rng):
        for x in ROAD_X:
            pole_positions = (-62, -43, -14, 14, 42, 63, 95)
            for y in pole_positions:
                self.prop("roads/electricity-pole-single", x + 7.55, y, 6.5)
                if y in (-43, 14, 63):
                    self.street_light(x - 7.2, y, 4.9, x - 3.0, z=.095)
            for start, end in pairwise(pole_positions):
                self.prop("roads/electricity-wires", x + 7.55, (start + end) / 2, .70, 90,
                          footprint=(2.25, end - start), z=5.42)
        self.street_light(-7.2, 42, 4.9, -3.0, z=.095)
        for x, y in ((-9, -12), (9, 12), (-94, 62), (94, -62), (76, 62), (-76, -62)):
            self.prop("roads/road-sign-warning", x, y, 2.35, 90 if y < 0 else -90)
        for x, y in ((14, -18), (22, -19), (-109, 20), (-105, 17), (66, 23), (20, 37)):
            self.prop("crate", x, y, .69)
        for x, y in ((25, -29), (-110, 30), (64, 28), (21, 39)):
            self.prop("roads/dumpster", x, y, 1.25)
        self.prop("industrial/shipping-container-a", -108, 36, 2.45, 90)
        for x in (-109, -105, -101, 105, 109, 113):
            self.prop("roads/construction-fence", x, -103, 1.65, 90)
        for x, y in ((-13, -32), (11, 33), (13, 62), (-13, 62), (72, 92), (98, 102), (-105, -89)):
            self.greenery(x, y, 5.2)
        for x in (-128, -105, -70, -51, -29, -13, 14, 34, 55, 71, 103, 120, 139):
            for y in (-88, -67, -39, -10, 10, 38, 67, 87, 109):
                if (rng.random() < .32 and not near_side_road(x, y, 4, 3)
                        and not any(a - 3 < x < b + 3 and c - 3 < y < d + 3 for a, b, c, d in self.obstacles)):
                    self.greenery(x, y, rng.uniform(3.2, 5.8))
        for x in (-112, -77, -35, 15, 35, 91, 126):
            self.prop("nature/rock_smallA", x, -110, .40)
        self.prop("7SyXZ62xR5", 107, 107, 4.5)
        self.prop("tFxdxO5clk", 110, 113, 4.0)

    def solid_prop(self, asset, x, y, height, footprint, heading=0, z=0):
        width, depth = footprint
        self.add_obstacle(x, y, width, depth)
        return self.prop(asset, x, y, height, heading, footprint, z)

    def add_obstacle(self, x, y, width, depth):
        self.obstacles.append((x - width / 2, x + width / 2, y - depth / 2, y + depth / 2))

    def sign(self, name, x, y, z, width, color, heading=0):
        root = self.scenery.attach_new_node(name)
        root.set_pos(x, y, z)
        root.set_h(heading)
        box(root, "sign enamel", (0, 0, 0), (width, .13, .66), color)
        text = TextNode(name)
        text.set_text(name)
        text.set_align(TextNode.A_center)
        text.set_text_color(.98, .93, .76, 1)
        face = root.attach_new_node(text)
        face.set_scale(.31)
        face.set_pos(0, -.076, -.098)
        face.set_light_off()

    def vending(self, x, y, color, heading):
        root = self.scenery.attach_new_node("vending machine")
        root.set_pos(x, y, .06)
        root.set_h(heading)
        self.add_obstacle(x, y, .87, .87)
        box(root, "painted cabinet", (0, 0, .91), (.87, .55, 1.82), color)
        box(root, "display trim", (0, -.285, 1.22), (.70, .03, .76), (.21, .24, .24, 1))
        box(root, "product light", (0, -.308, 1.51), (.62, .025, .11), (.87, .89, .78, 1)).set_light_off()
        for i, tint in enumerate(((.86, .59, .31, 1), (.70, .80, .66, 1), (.86, .66, .64, 1)) * 2):
            box(root, "drink", (-.26 + .103 * i, -.31, 1.24), (.059, .024, .17), tint)
        box(root, "coin slot", (.22, -.29, .87), (.08, .025, .045), (.71, .71, .62, 1))
        box(root, "delivery hatch", (-.08, -.29, .39), (.36, .035, .12), (.24, .26, .24, 1))

    def frontages(self):
        root = self.scenery
        # Taxi stand forecourt and storefronts turn toward the public road, not towards back lots.
        self.ground("forecourt paving", [quad(12.0, 46, 9.0, 17.0, .065), quad(17, 36, 12, 3, .058),
                                        quad(13, -26, 10.1, 13, .055), quad(111, 92, 12, 19, .061),
                                        quad(-112, -94, 12, 14, .052), quad(134, -99, 12, 14, .054)],
                    (.97, .87, .72, 1), tile=1.6)
        for y in range(39, 54):
            for x in (9.1, 9.4):
                box(root, "tactile paving", (x, y, .079), (.22, .76, .012), (.81, .61, .26, 1))
        for x, y, heading, name, color in (
            (9.5, 40.2, -63, "SHIOSAKI STATION", (.16, .37, .39, 1)),
            (9.4, -32, -63, "BAY MOTOR WORKS", (.42, .30, .20, 1)),
            (115.8, 84.2, 0, "SHRINE LANE", (.20, .37, .32, 1)),
            (-116.8, 84.2, 0, "HILLSIDE", (.20, .37, .32, 1)),
            (-116.8, -87, 180, "FISHING YARD", (.35, .29, .20, 1)),
            (116.7, -87, 180, "BAY WALK", (.21, .35, .36, 1)),
        ):
            self.sign(name, x, y, 2.45, 3.5 if x < 20 and x > 0 else 2.2, color, heading)
            box(root, "sign post", (x, y, 1.06), (.11, .11, 2.12), (.46, .45, .39, 1))
        for x, y, heading, color in ((10.2, 42, -90, (.63, .18, .16, 1)),
                                      (10.2, 43.1, -90, (.19, .41, .47, 1)),
                                      (112, 90, 43, (.54, .23, .16, 1))):
            self.vending(x, y, color, heading)
        for x, y, width, tint in ((11.0, 43.9, 2.6, (1, .78, .53)),
                                  (11.0, 48.4, 2.6, (.59, .87, 1)),
                                  (11.94, -25.5, 3.0, (1, .71, .47)),
                                  (8.4, 17.4, 2.3, (.66, .92, .85))):
            window = box(self.root, "lit shop glazing", (x, y, 1.85), (.09, width, .70), (*tint, 1))
            self.light_fixture(window, x - .24, y, 1.67, x - 6, tint)
        for x, y, heading in ((11, 49.5, -90), (11, 51.2, -90), (111, 95, 0)):
            bench = box(root, "timber seat", (x, y, .56), (1.42, .42, .11), (.47, .32, .22, 1))
            bench.set_h(heading)
            for offset in (-.48, .48):
                dx, dy = (0, offset) if heading else (offset, 0)
                box(root, "bench foot", (x + dx, y + dy, .28), (.14, .17, .50), (.39, .39, .34, 1))
        for kind, x, start, end, _ in SIDE_ROADS:
            direction = 1 if start > 0 else -1
            y = start if direction > 0 else end
            for dy in (10, 25):
                self.prop("roads/electricity-pole-single", x + 5.0, y + direction * dy, 5.6)
            self.prop("roads/electricity-wires", x + 5, y + direction * 17.5, .57, 90,
                      footprint=(1.9, 15), z=4.68)
            self.street_light(x - 4.5, y + direction * 19, 4.4, x)
            self.prop("roads/road-sign-warning", x + 4.35, y + direction * 7.2, 1.95, 180 if direction < 0 else 0)
            for dy in (15, 20, 25):
                self.solid_prop("roads/construction-fence", x - 5.9, y + direction * dy, 1.30,
                                (.23, 4.8), 90)
            for side, dy in ((1, 28), (1, 20), (-1, 13)):
                rock = self.prop("nature/rock_smallA", x + side * 4.8, y + direction * dy, .37)
                rock.set_color_scale(.74, .74, .62, 1)
            if kind == "lane":
                for px, py, house, heading in ((x + 12, 96, "b", 90), (x + 12, 111.5, "h", 90),
                                                (x - 11.6, 105, "m", -90)):
                    if x > 0 and px < x:
                        continue  # Shrine grounds, not another house parcel.
                    if x < 0 and any(a - 5 < px < b + 5 and c - 6 < py < d + 6
                                     for a, b, c, d in self.obstacles):
                        continue
                    self.building(f"suburban/building-type-{house}", px, py, 8, 8.7, 4.7, heading)
                self.greenery(x + 6.8, y + 28, 4.8)
                self.greenery(x - 9, y + 25, 4.4)
                self.ground("shrine and hillside turnout", [quad(x, 109, 6, 7, .015)], (.73, .67, .56, 1))
                for px in (x - 3.9, x + 3.9):
                    self.prop("nature/plant_bush", px, 112.9, .92)
                if x > 0:
                    self.ground("shrine approach", [quad(112.6, 106.3, 17.8, 2.15, .012)], (.79, .71, .58, 1))
                    for px, py in ((108, 104), (112, 105), (117, 106), (117, 111), (114, 115)):
                        box(root, "garden stone cap", (px, py, .22), (.55, .50, .13), (.61, .65, .56, 1))
                        box(root, "garden stone base", (px, py, .10), (.49, .43, .22), (.41, .47, .40, 1))
                    for px, py in ((106, 101), (109, 103), (115, 107), (115, 113), (104, 108), (105, 113)):
                        self.prop("nature/plant_bush", px, py, .67)
        self.solid_prop("industrial/shipping-container-a", -113, -97, 2.45, (5.9, 2.48), 0)
        self.solid_prop("industrial/shipping-container-a", -114, -102, 2.45, (5.9, 2.48), 0).set_color_scale(.73, .90, .91, 1)
        for x, y in ((-116, -92), (-114.6, -92), (-115.3, -93.1), (132, -97), (133.4, -97), (113, 93)):
            self.solid_prop("crate", x, y, .69, (.78, .78))
        self.prop("roads/dumpster", 134, -103, 1.22, 180)
        for x, y, angle in ((-115, -111, 12), (131.5, -110, -18), (137, -112, 32)):
            dock = box(root, "beach landing", (x, y, .085), (2.1, 3.4, .17), (.42, .37, .30, 1))
            dock.set_h(angle)
            for dx in (-.77, .77):
                box(dock, "mooring bollard", (dx, -1.41, .31), (.18, .18, .57), (.35, .37, .34, 1))
        for x in (-139, -131, -114, -96, -69, -40, -32, 24, 30, 71, 95, 109, 133, 140):
            self.prop("nature/rock_smallA", x, -115.0 + 1.2 * sin(x / 8), .45 + .22 * sin(x))
        for x in (-139, -132, -113, -108, 108, 112, 134, 140):
            self.prop("nature/plant_bush", x, -109 + sin(x), .62).set_color_scale(.83, .91, .68, 1)
        for x in (118.6, 127.4):
            for y in (-108.5, -105.8):
                box(root, "bay path bollard", (x, y, .45), (.19, .19, .90), (.56, .48, .34, 1))
        for x in (-139, -105, -65, -46, 42, 63, 101, 138):
            if not any(a - 2 < x < b + 2 and c - 2 < 109 < d + 2 for a, b, c, d in self.obstacles):
                self.greenery(x, 109, 4.5)

    def greenery(self, x, y, height):
        self.prop("nature/tree_oak", x, y, height)
        self.prop("nature/plant_bush", x + 1.9, y - 1.5, .95)

    @staticmethod
    def on_road(x, y):
        return (abs(y) <= 111 and any(abs(x - lane) <= 6 for lane in ROAD_X)
                or abs(x) <= 142 and any(abs(y - lane) <= 6 for lane in ROAD_Y))

    def building(self, asset, x, y, width, depth, height, heading=0):
        self.solid_prop(asset, x, y, height, (width, depth), heading)
        if asset != "station":
            box(self.scenery, "building apron", (x, y, .012), (width + 1.9, depth + 2.1, .07), (.42, .43, .40, 1))
