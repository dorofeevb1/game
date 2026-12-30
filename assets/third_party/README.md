# Third-party asset attribution

## Cars

**Toyota AE86** by [IvOfficial (Ivan Razza)](https://poly.pizza/u/IvOfficial). The creator's [Poly Pizza model page](https://poly.pizza/m/ZEFWmOPSgh) describes this as their first low-poly 3D model and lists [CC BY 3.0 Unported](https://creativecommons.org/licenses/by/3.0/). The separate Sketchfab listing is a different edition; this distribution uses the Poly Pizza file and its stated license.

- `ivofficial_toyota_ae86.glb`: original editable [GLB from the model page's CDN](https://static.poly.pizza/a8c624d0-fb82-41c9-b5f4-0bb77d62d56a.glb), 829,404 bytes. SHA-256: `23a72bc764a1093455e742bfffb9c78ee8eb2bb1e6f977965ce326c40c1c70c4`.
- `ivofficial_ae86_palette.png`: unchanged 256×256 PNG extracted from the GLB for Panda3D's Assimp loader. SHA-256: `aef2398695fbc319373e2a7b69deeec4bed956fd122602f95dcb57679d0a69dc`.
- Integration changes only: omit the source camera at runtime, convert orientation to Z-up/+Y forward, center between the axles, scale to 2.40 m wheelbase, and bind the extracted palette with nearest filtering. No mesh was remodelled. Original Toyota/Trueno badges remain; the model license does not grant trademark rights or imply endorsement.

| In-game car / file | Original author and source | License |
| --- | --- | --- |
| Akebara 160 / `cars/ivofficial_mazda_rx7.glb` | IvOfficial (Ivan Razza), [Mazda RX-7](https://poly.pizza/m/SnIoWlh7S2) ([original GLB](https://static.poly.pizza/69f2fddf-f111-4baf-93be-24ba26111602.glb)). The preview matches the second-generation FC coupe; [Mazda dates the FC launch to October 1985](https://www2.mazda.com/en/stories/craftmanship/greatcar/p15.html). | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| Yunagi Wagon / `cars/ggbot_psx/Car.obj`, `Car.mtl`, `car.png` | GGBotNet, Car 01 (station wagon), [PSX Style Cars](https://ggbot.itch.io/psx-style-cars) ([August 2023 archive](https://opengameart.org/sites/default/files/psx_style_cars_by_ggbot_august2023.zip)) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| Kisaribi S / `cars/sport.glb` | Nick Ladd, [80s Car](https://poly.pizza/m/7tPSW5UYD20) ([original GLB](https://static.poly.pizza/31c953b7-83c1-4b89-8a6b-08615e0a6567.glb)) | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| Kitashio L / `cars/ggbot_psx/Car5.obj`, `Car5.mtl`, `car5.png` | GGBotNet, Car 05 (sedan), [PSX Style Cars](https://ggbot.itch.io/psx-style-cars) ([August 2023 archive](https://opengameart.org/sites/default/files/psx_style_cars_by_ggbot_august2023.zip)) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |

The four cars in the table are centered, grounded, oriented and uniformly scaled at runtime. The original source meshes and textures are unchanged. The RX-7 uses the embedded palette; its source GLB SHA-256 is `1d612b7efea9566f62878d08c1d9b12810bf2dd1089e1daf94bbad073c3b8ff6`. Only the OBJ, MTL and selected paint textures from the GGBotNet pack are distributed; no audio is included. Original vehicle marks may be visible; no endorsement implied.

Kisaribi S is an unbranded, stylized 1980s sports car. Its wedge, pop-up-style headlights and rear wing are period cues, but the author does not identify a Japanese prototype, so it is not presented as an authentic Japanese model. The wagon and sedan are also generic models from their source pack.

## Town and road surface

| Local files | Original author and source | License |
| --- | --- | --- |
| `town/station.glb` | Andrew-John Hickman, [Japanese Train Station](https://poly.pizza/m/f2ZQl-lX0gM), based on a station in Sakai ([original GLB](https://static.poly.pizza/ccf5dbb3-a5fe-46be-9bc3-e093793eb5c1.glb)) | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| `town/7SyXZ62xR5.glb`, `.png` | Quaternius, [Torii Gate](https://poly.pizza/m/7SyXZ62xR5) ([original GLB](https://static.poly.pizza/594cc1dd-8f4c-4c8c-a5d5-854d7cb36296.glb)) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `town/tFxdxO5clk.glb`, `.png` | Kay Lousberg, [Shrine](https://poly.pizza/m/tFxdxO5clk) ([original GLB](https://static.poly.pizza/f0d0520b-ae81-47ae-9b4b-726773e1227a.glb)) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `town/crate.glb` | Quaternius, [Crate](https://poly.pizza/m/3OEFd1AWfa) ([original GLB](https://static.poly.pizza/f5ed50d1-1317-4c50-befc-cda0380a6c9c.glb)) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `town/mountain.glb` | Quaternius, [Mountain](https://poly.pizza/m/XY4ej3Zg3I) ([original GLB](https://static.poly.pizza/fdad940c-9adb-404a-acd0-bd728e8e3159.glb)) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `town/roads/`: `construction-fence`, `dumpster`, `electricity-pole-single`, `electricity-wires`, `light-curved`, `road-sign-warning` and `Textures/colormap.png` | Kenney, [City Kit (Roads) 2.2](https://kenney.nl/assets/city-kit-roads) ([archive](https://opengameart.org/sites/default/files/kenney_city-kit-roads_2.2.zip)) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `town/industrial/`: `building-a`, `building-f`, `shipping-container-a` and `Textures/colormap.png` | Kenney, [City Kit (Industrial) 2.0](https://kenney.nl/assets/city-kit-industrial) ([archive](https://opengameart.org/sites/default/files/kenney_city-kit-industrial_2.0.zip)) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `town/commercial/`: `building-e`, `building-i`, `building-n` and `Textures/colormap.png` | Kenney, [City Kit (Commercial) 2.1](https://kenney.nl/assets/city-kit-commercial) ([archive](https://opengameart.org/sites/default/files/kenney_city-kit-commercial_2.1.zip)) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `town/suburban/`: `building-type-b`, `building-type-h`, `building-type-m` and `Textures/colormap.png` | Kenney, [City Kit (Suburban) 2.0](https://kenney.nl/assets/city-kit-suburban) ([archive](https://opengameart.org/sites/default/files/kenney_city-kit-suburban_2.0.zip)) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `town/nature/`: `plant_bush`, `rock_smallA`, `tree_oak`, `tree_pineDefaultA` | Kenney, [Nature Kit 2.1](https://kenney.nl/assets/nature-kit) ([archive](https://opengameart.org/sites/default/files/Nature%20Kit%20%282.1%29.zip)) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `asphalt_02_diff_1k.jpg` | Rob Tuytel / Poly Haven, [Asphalt 02](https://polyhaven.com/a/asphalt_02) ([1K diffuse JPG](https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/asphalt_02/asphalt_02_diff_1k.jpg), MD5 `fa19772d4817754c3efab708c651f5a8`) | [CC0](https://polyhaven.com/license) |

The town models are placed, reoriented and resized at runtime. The station is fitted to the Taxi Stand parcel; the mountain, trees, bushes and rocks use a muted runtime palette. The Torii Gate and Shrine PNGs are extracted unchanged from their GLBs to work with Panda3D/Assimp. The Kenney houses and shops are generic, not reproductions of Japanese buildings. Terrain, sidewalks, paint, storm drains, shoreline, puddles, signs and vending cabinets are original runtime geometry. The packed-aggregate texture is generated locally by `world.py`; the third-party asphalt image repeats every 3 m. No additional downloads were used for the neighborhood.
