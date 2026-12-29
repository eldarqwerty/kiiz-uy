# Киіз үй

A Kazakh yurt, taken apart and put back together as you scroll: **[eldarqwerty.github.io/kiiz-uy](https://eldarqwerty.github.io/kiiz-uy/)**

[На русском](README.ru.md)

![The yurt folds into a stack of parts, then the lattice opens, the ring goes up, the poles and the felt follow, tea is served inside, and night falls by the swing](docs/preview.webp)

A yurt is usually shown as a symbol. This site shows it as a mechanism: a house without nails that a family could put up in an hour or two. One scroll through the page is one day on the steppe, from 06:00 to 22:00. The text is in Kazakh, Russian and English.

## What to try

- **Pull the lattice.** The slider opens and closes the wall. The numbers under it come from the same formula that moves the model.
- **Move the sun.** Inside the yurt, light falls through the roof ring and travels across the wall, the way people used to tell the time.
- **Play the dombyra.** It leans against the wall. Click the strings or press the button.
- **Pour tea.** Press the button or click the samovar: the bowl slides under the tap, fills halfway and comes back.
- **Rock the besik.** The cradle stands to the right of the dombyra.
- **Push the swing.** The altybaqan outside is a real pendulum.
- **Change the season.** The ornament button at the top switches between spring with tulips, bright summer with the sun in the sky, golden autumn with cranes, leaves and tumbleweed, and snowy winter.
- **Make your own pattern.** The same panel offers two colours and four ornaments, and saves the finished yurt as a picture.
- **Meet the caravan.** Camels bring the dismantled yurt. They walk only while you scroll.
- **Turn the sound on.** The speaker button adds wind, larks, sheep, children laughing, a separate sound for each stage of the yurt, a quiet dombyra by the swing, tea on the boil, the creak of the swing, crickets and a fire. All of it is synthesised in the browser.
- **Scroll back up.** Everything comes apart in reverse order.

| | |
|---|---|
| ![The lattice wall and the door](docs/lattice.jpg) | ![Sixty roof poles rising around the ring](docs/poles.jpg) |
| ![Sunlight falling through the roof ring onto the carpet](docs/inside.jpg) | ![A family drinking tea around a low table with a samovar](docs/tea.jpg) |
| ![A six-pole swing at sunset, a horse beside it and snowy mountains behind](docs/altybaqan.jpg) | ![The yurt at night, lit by a fire](docs/night.jpg) |
| ![Camels have brought the dismantled yurt](docs/caravan.jpg) | ![Winter: snow on the yurt, the mountains and the steppe](docs/winter.jpg) |

## How it works

**The wall is a real scissor mechanism.** Slats never stretch. The distance between two joints, `SLAT`, is fixed, so when a cell gets wider it has to get lower:

```js
const w = lerp(FOLD, cellW, open);        // half-width of a cell
const h = Math.sqrt(SLAT * SLAT - w * w); // half-height follows from it
```

The wall bends from a flat bundle into a circle at the same time. It is made of 864 slat segments drawn in a single call.

**The scene depends only on scroll position.** Camera, sun, felt and poles are all functions of one number, so scrolling backwards needs no extra code and never gets out of step.

**The sun is where it should be.** Its height and direction are calculated for 48.6° N, the latitude of Ulytau, on a summer day. The patch of light inside is not painted: it is the actual shadow of the roof ring.

**The family and the young people by the swing are formulas.** Each person is a set of rounded capsules blended into one distance function. The script [`people.mjs`](models/src/people.mjs) turns it into a mesh in advance and simplifies it, keeping detail in faces and folds. The file is 650 KB.

**The mountains are baked once.** The relief is a ridged noise function. The graphics card computes its fine detail a single time and stores it as a normal map, so rock and snow stay cheap to draw.

**The swing keeps its own time.** Its period is `2π√(L/g)`: with 2.5 m ropes that is 3.2 seconds, however hard you push, as long as the swing is not too wide.

**The wolf skin is made of layers.** Sixteen copies of one sheet, each keeping fewer hairs than the one below.

**The horses are one Blender model.** The body is sculpted by formula, then Blender reduces it from 438,000 triangles to 11,000 and keeps the fine relief in a normal map. The file is 650 KB. A shader walks the legs, bends the neck to the grass and swings the tail, so the whole herd shares one mesh. The scripts are in [`models/src`](models/src).

**Camels, sheep and the tazy dog share one 80 KB file.** They are made in Blender with the same scripts and have no textures: colour and soft shading are stored in the vertices. The model files load after the page has opened, and the site works without them. A shader does the walking, galloping and running.

**The seasons are three numbers.** They change the grass, light, clouds, snow and sky in the shaders, so switching rebuilds nothing. In summer the sun is drawn in the north so that it is in view, which is artistic licence. Inside the yurt its position is calculated.

**Only what you can see is drawn.** The grass is split into sectors, and those behind the camera are skipped. Inside the yurt the steppe is not drawn at all. The ground fills half the screen, so it takes its large patches and cloud shadows from the vertices instead of computing them for every pixel.

**The steppe shares one map of colour.** The ground, every blade of grass and the cloud shadows read the same noise, so patches of green and dry grass match up. The path, the hearth and the ground under the swing are worn bare.

**The rest is generated in code.** Apart from the three model files there are no ready-made assets: no photos and no sound recordings. The ornament is drawn on a canvas with Bézier curves, the clouds are blurred circles, and the dombyra is synthesised from noise with the Karplus–Strong algorithm.

**New scenes do not start with a stutter.** Shaders are compiled in the background, and models are sent to the graphics card in advance, in small portions.

**It lightens itself when a device is slow.** If frames run late, it lowers resolution and grass step by step. If that does not help, it stops. An early version, before the herd, the mountains and the tea, held 60 fps at 3360 × 1744 on the one laptop where it was measured. The current one draws more and has not been measured on a real phone yet.

**It still reads without 3D.** If WebGL or the CDN is unavailable, the page shows the full text without the scene.

## Run it

The site is `index.html` plus three model files, with no build step. You need an internet connection, because the libraries and the font load from a CDN.

```bash
git clone https://github.com/eldarqwerty/kiiz-uy.git
cd kiiz-uy
python3 -m http.server 8000
```

Then open http://localhost:8000.

Built with [Three.js](https://threejs.org), [GSAP](https://gsap.com), [Lenis](https://lenis.darkroom.engineering) and the [Commissioner](https://fonts.google.com/specimen/Commissioner) typeface, which has all the Kazakh letters.

## What is simplified

- The dimensions describe a typical six-section yurt. They were not measured from a specific one.
- Real lattice sections have shorter slats at the edges and leather knots at the joints.
- The felt is unrolled by a shader. Ropes and ties are not modelled.
- The mountains are a collective image: snowy peaks like these stand in the Altai and the Alatau, not in Ulytau, whose latitude the sun uses.
- The altybaqan has one seat. A real one often had several rope loops, so that two people could swing facing each other.

## Sources

- [UNESCO: traditional knowledge and skills in making yurts](https://ich.unesco.org/en/RL/traditional-knowledge-and-skills-in-making-kyrgyz-kazakh-and-karakalpak-yurts-turkic-nomadic-dwellings-02284)
- [Kapital.kz: how a Kazakh yurt is assembled](https://kapital.kz/gosudarstvo/31336/master-klass-po-sboru-kazakhskoy-yurty.html) (in Russian)
- [About Kazakhstan: structure and assembly time](https://about-kazakhstan.com/kazakh-yurt/)
- [Orexca: the south-facing door and telling time by the sun](https://www.orexca.com/rus/kazakhstan/culture/dwellings.htm) (in Russian)

## Author

Eldar Kenzhebayev: [GitHub](https://github.com/eldarqwerty), [Telegram](https://t.me/diedfromsymphony)

The code was written with Claude, an AI assistant by Anthropic.
