TerraTCG Card Art Generator



A small Python tool that turns card artwork into Terraria-sized card textures by

placing the artwork under a transparent frame PNG. The project includes four

small examples: a default/Normal card, a Spell, a Fusion, and an Xyz card.

Requirements

\- Windows with Python 3 installed (Python 3.10 or newer recommended).

\- Pillow, installed automatically by setup\_and\_generate.bat if it is missing.

You can also install the dependency yourself from this folder:

py -3 -m pip install -r requirements.txt

Quick start

1\. Put your source card images in CardArts/.

2\. Open CardSettings.json and add settings for cards that need a non-default

&#x20;  frame or a custom artwork offset. The key is the source filename without its

&#x20;  extension, for example BlueEyesWhiteDragon for BlueEyesWhiteDragon.png.

3\. Run setup\_and\_generate.bat the first time, or generate.bat once Pillow is

&#x20;  installed.

4\. The generated PNG textures are placed in FinishedArt/ by default.

The generator creates the output folder automatically. Existing output files are

not overwritten by a direct Python run unless --overwrite is supplied; the

provided batch files already supply that flag.



TerraTCGCardArtGenerator/

├── CardArts/              # Source artwork images (four examples included)

├── Frames/                # Transparent card frame PNGs

├── FinishedArt/           # Generated final PNG textures (default destination)

├── CardSettings.json      # Per-card frame/offset/output settings

├── config.json            # Global settings and output destination

├── generate\_cards.py      # Main generator

├── generate.bat           # Run the generator

├── setup\_and\_generate.bat # Check Python, install Pillow if needed, then generate

└── requirements.txt       # Python dependencies



CardSettings.json intentionally contains one example of each card type:

{

&#x20; "GaiaTheFierceKnight": {

&#x20;   "art\_offset": \[0, 10]

&#x20; },

&#x20; "SpellbookOfSecrets": {

&#x20;   "frame": "SpellFrame.png"

&#x20; },

&#x20; "GreatKingMagnus": {

&#x20;   "frame": "FusionFrame.png"

&#x20; },

&#x20; "MechBeastAeroboros": {

&#x20;   "frame": "XyzFrame.png"

&#x20; }

}

\- Normal/default card: No frame setting is needed. The generator uses

&#x20; NormalFrame.png from config.json automatically. The Gaia example also

&#x20; demonstrates a \[0, 10] artwork offset.

\- Spell: Set "frame": "SpellFrame.png".

\- Fusion: Set "frame": "FusionFrame.png".

\- Xyz: Set "frame": "XyzFrame.png".

A settings key should match the source filename stem. Matching ignores case,

spaces, underscores, and hyphens. If the in-game texture name differs from the

source art filename, set "output\_name": "RegisteredCardName.png".



Per-card options

Only include values that differ from config.json defaults. Common options are:

Setting	Purpose

frame	Frame PNG from Frames/; omitted means the configured default frame.

art\_offset	\[x, y] artwork shift in output pixels. Positive X moves the visible art right; positive Y moves it down.

focal\_point	\[x, y] crop focus from 0.0 to 1.0; default is \[0.5, 0.5] (center).

fit\_mode	cover fills the artwork window; contain shows all source art with possible padding; stretch fills by stretching.

source\_mode	auto, art, or full\_card. auto detects common full Yu-Gi-Oh! card scans by size and aspect ratio.

source\_crop	Optional custom normalized source crop: \[left, top, right, bottom], each from 0.0 to 1.0.

full\_card\_crop	Optional crop used when the source is a full card scan instead of an artwork-only image.

output\_name	Optional output PNG filename, useful when source and registered card names differ.

canvas\_size	Optional \[width, height] override for a card.

art\_rect	Optional artwork window \[x, y, width, height] override.



How artwork offsets work

art\_offset is measured in output pixels and changes the crop position while

keeping the artwork window filled. \[0, 10] moves the visible artwork down by

10 pixels; \[0, -10] moves it up by 10 pixels.



Some source images do not have enough extra pixels around the crop to allow a

large shift. The generator now detects that situation and zooms the source only

as much as needed to honor the requested offset instead of silently clamping the

shift. Very large offsets therefore zoom the image farther in. If a card still

looks incorrectly framed, try smaller changes (for example 2–5 pixels at a

time) and compare the generated result in FinishedArt/.



The Gaia example uses a full-card scan at 813x1185 pixels. Its per-card offset is

included as a regression example for this full-card crop behavior. The filename

spelling is GaiaTheFierceKnight (with Fierce).

Global configuration

Open config.json to change settings used by all cards:

\- card\_art\_dir: source image folder (default CardArts).

\- frame\_dir: transparent frame folder (default Frames).

\- card\_settings\_file: per-card JSON file (default CardSettings.json).

\- output\_dir: destination for generated textures (default FinishedArt).

\- canvas\_size: output texture size (default 135x180).

\- art\_rect: artwork window \[x, y, width, height] (default \[12, 18, 112, 76]).

\- default\_frame: frame used when a card has no frame override (default NormalFrame.png).

\- fit\_mode, focal\_point, and full\_card: global image fitting and full-card scan detection settings.

Paths in config.json are resolved relative to the folder containing that config

file. You can use an absolute path for output\_dir, or override it for one run

with --output-dir:

py -3 generate\_cards.py --overwrite --output-dir "D:/MyTerraria/CardTextures"

Changing output\_dir does not change the source artwork or frame folders.

Frame files

Frame PNGs should normally be the same dimensions as canvas\_size (135x180 by

default). The picture/artwork window should be transparent. The generator draws

artwork first and composites the frame over it, so opaque frame borders remain

visible while the art appears through the transparent window.



NormalFrame.png is the default. Do not add it to a card's settings unless you

specifically want to document/override the default. Other frames in Frames/

are available as optional frame choices.

Running from the command line

\# Generate into config.json's output\_dir, replacing existing PNGs

py -3 generate\_cards.py --overwrite



\# Use a different output folder for one run

py -3 generate\_cards.py --overwrite --output-dir "D:/CardTextures"



\# Also save duplicate previews in the configured preview folder

py -3 generate\_cards.py --overwrite --previews



\# Run internal image/crop regression tests

py -3 generate\_cards.py --self-test



\# Use another config file

py -3 generate\_cards.py --config "D:/MyConfig/cardgen.json" --overwrite

Useful options:

\- --overwrite: replace output files that already exist.

\- --output-dir PATH: override output\_dir for this run. Relative paths are

&#x20; relative to the selected config file's folder.

\- --previews: save an additional copy in the configured preview\_dir.

\- --self-test: run temporary tests without using or changing your card images.

\- --config PATH: use a different JSON config file.



Troubleshooting

\- A card uses the Normal frame: check that its CardSettings.json key

&#x20; matches the source image stem and that its frame value is spelled correctly.

\- A card offset appears not to work: check that the per-card key matches the

&#x20; actual source filename. The generator prints the matched key and offset. The

&#x20; updated cover-fit logic expands the crop when needed for larger offsets.

\- The generated file has the wrong name: use output\_name in that card's

&#x20; settings, including the .png extension.

\- A frame-size error appears: resize the frame to canvas\_size, or set

&#x20; resize\_frame\_if\_needed to true only if stretching the frame is intended.

\- Pillow is missing: run setup\_and\_generate.bat or install

&#x20; requirements.txt as shown above.

