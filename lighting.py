"""Cyclic art-directed light, plus inexpensive textured light pools."""

from dataclasses import dataclass
from functools import lru_cache
from math import hypot

from panda3d.core import CardMaker, Material, PNMImage, Texture, TransparencyAttrib


@dataclass(frozen=True)
class LightState:
    ambient: tuple
    key: tuple
    sky: tuple
    heading: float
    pitch: float
    fixtures: float
    fog: tuple


# Heading wraps across midnight by 360 degrees, not by reversing across the district.
KEYFRAMES = (
    (0, (.25, .31, .45), (.24, .33, .50), (.08, .12, .23), -190, -35, 1, (100, 520)),
    (5, (.28, .34, .45), (.27, .33, .48), (.15, .20, .31), -125, -23, .95, (100, 520)),
    (7, (.45, .47, .54), (.88, .53, .34), (.62, .51, .49), -95, -14, .22, (120, 565)),
    (12, (.56, .63, .73), (.79, .76, .64), (.42, .62, .79), -45, -64, .02, (140, 580)),
    (16, (.49, .56, .64), (.85, .72, .52), (.48, .63, .74), 39, -38, .08, (125, 560)),
    (18.4, (.37, .37, .49), (.97, .44, .23), (.81, .46, .32), 83, -12, .62, (110, 510)),
    (20.2, (.26, .30, .45), (.30, .34, .53), (.13, .16, .31), 114, -25, .95, (100, 520)),
    (24, (.25, .31, .45), (.24, .33, .50), (.08, .12, .23), 170, -35, 1, (100, 520)),
)


def mix(a, b, amount):
    return tuple(x + (y - x) * amount for x, y in zip(a, b))


def light_state(hour, rain):
    hour %= 24
    for left, right in zip(KEYFRAMES, KEYFRAMES[1:]):
        if hour < right[0]:
            break
    t = (hour - left[0]) / (right[0] - left[0])
    t = t * t * (3 - 2 * t)
    ambient, key, sky = (mix(left[i], right[i], t) for i in (1, 2, 3))
    heading, pitch, fixtures = mix(left[4:7], right[4:7], t)
    fog = mix(left[7], right[7], t)
    return LightState(mix(ambient, (.32, .39, .49), rain * .47),
                      mix(key, (.22, .31, .43), rain * .73),
                      mix(sky, (.22, .30, .40), rain * .64), heading, pitch,
                      min(1, fixtures + rain * .22), mix(fog, (65, 340), rain))


MAX_LOCAL_LIGHTS = 4
LOCAL_RANGE = 30


def nearby_lights(sources, x, y):
    distances = [(hypot(x - u, y - v), i) for i, (u, v) in enumerate(sources)]
    return {i: (1 - (d / LOCAL_RANGE) ** 2) ** 2
            for d, i in sorted(distances)[:MAX_LOCAL_LIGHTS] if d < LOCAL_RANGE}


def finish(roughness, specular):
    material = Material()
    material.set_roughness(roughness)
    material.set_specular((*specular, 1))
    return material


@lru_cache(maxsize=1)
def soft_texture():
    image = PNMImage(64, 64, 4)
    image.fill(1, 1, 1)
    for y in range(64):
        for x in range(64):
            radius = ((x - 31.5) ** 2 + (y - 31.5) ** 2) / 30 ** 2
            image.set_alpha(x, y, max(0, 1 - radius) ** 2.4)
    texture = Texture("soft falloff")
    texture.load(image)
    texture.set_minfilter(Texture.FT_linear_mipmap_linear)
    texture.set_wrap_u(Texture.WM_clamp)
    texture.set_wrap_v(Texture.WM_clamp)
    return texture


def soft_card(parent, name):
    card = CardMaker(name)
    card.set_frame(-1, 1, -1, 1)
    node = parent.attach_new_node(card.generate())
    node.set_texture(soft_texture())
    node.set_transparency(TransparencyAttrib.M_alpha)
    node.set_light_off()
    node.set_depth_write(False)
    return node


def light_pool(parent, x, y, z, width, length, heading=0):
    node = soft_card(parent, "soft light pool")
    node.set_pos(x, y, z)
    node.set_hpr(heading, -90, 0)
    node.set_scale(width, 1, length)
    return node
