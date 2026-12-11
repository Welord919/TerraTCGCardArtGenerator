# TerraTCG Card Art Generator

A small Python tool that turns source card artwork into Terraria-sized card textures. It places the artwork underneath a transparent frame PNG and exports a finished PNG for use by the mod.

This repository includes the card artwork and the full `CardSettings.json` file so people can inspect the included artwork, frame choices, offsets, crop settings, and output-name mappings.

## Requirements

- Windows, Linux, or macOS.
- Python 3.10 or newer recommended.
- Pillow, the image-processing library listed in `requirements.txt`.

The launchers can install Pillow when it is missing:

- Windows: `setup_and_generate.bat` checks Python and installs Pillow if needed.
- Linux/macOS: `generate.sh` creates a local `.venv` and installs Pillow there if the selected Python environment does not already have it.

You can also install Pillow manually. On Windows use `py -3 -m pip install -r requirements.txt`; on Linux/macOS use `python3 -m pip install -r requirements.txt` (a virtual environment is recommended).

## Quick start

1. Put source images in `CardArts/`. The repository includes the current card-art collection.
2. Open `CardSettings.json` and add or edit settings for cards that need a non-default frame, an artwork offset, or a different output filename. The setting key is the source image filename without its extension. For example, `BlueEyesWhiteDragon` matches `CardArts/BlueEyesWhiteDragon.png`.
3. Open `config.json` and check `output_dir` so it points to the folder where you want the finished card textures to be written.
4. Launch the generator for your operating system:
   - Windows: run `setup_and_generate.bat` the first time, or `generate.bat` after Pillow is installed.
   - Linux/macOS: run `./generate.sh` from a terminal. If the executable permission is not set, run `bash generate.sh` instead.
5. The generated PNGs are written to `output_dir`. The folder is created automatically.

All provided launchers pass `--overwrite`, so generated files with the same names are replaced. A direct Python run does not overwrite existing files unless `--overwrite` is supplied. The launchers also request preview copies using `--previews`.

The shell launcher is safe to run from another working directory: it locates the generator files relative to `generate.sh`, then uses the `config.json` beside the Python script. The configured `output_dir` determines where the finished card textures are saved.

## Card art sizes, output dimensions, and automatic fitting

You do **not** need to resize every source image to one exact size before putting it in `CardArts/`. The generator automatically scales each image to fit the artwork window defined in `config.json` (or overridden for an individual card in `CardSettings.json`). This section collects the sizing and fitting rules in one place.

### Finished card texture size

The default finished texture is:

| Part | Default size / value | Meaning |
|---|---:|---|
| Finished canvas | **135 × 180 px** | Width × height of the exported card texture. |
| Artwork window | **112 × 76 px** | Width × height of the area where the card art appears. |
| Artwork window position | **X: 12, Y: 18 px** | Top-left position of the artwork window on the finished canvas. |
| Default frame | `NormalFrame.png` | The frame drawn over the artwork. |

Frame PNGs should normally be exactly the same size as the finished canvas: **135 × 180 pixels**. The area where card artwork should appear must be transparent in the frame. The generator draws the resized artwork first and composites the frame over it, leaving the frame borders and details visible.

If you change `canvas_size`, make sure the frame PNGs use the new canvas dimensions too. Adjust `art_rect` if the artwork window needs to move or change size.

### Source artwork size

Source files in `CardArts/` can have different pixel dimensions and file formats. Supported formats include PNG, JPG, JPEG, WEBP, BMP, TIF, and TIFF. The source image does **not** have to be 112 × 76 pixels; that is the default destination window, not a required input size.

The included card-art collection contains source images at **813 × 1185** and **268 × 391 pixels**. Both sizes work with the current automatic full-card detection settings. Larger, clean source images are generally preferable because they preserve more detail when scaled down.

### How automatic fitting works

The default `fit_mode` is `cover`. The generator automatically scales source artwork to fit the configured artwork window:

1. It scales the source image proportionally until the artwork window is completely filled.
2. It crops any extra image area that extends beyond the window.
3. It places the result inside `art_rect` before drawing the transparent frame on top.

A source image that is too large, too small, too wide, or too tall is automatically resized to the artwork window. With `cover`, the image keeps its proportions and is not stretched. If the source and destination window have different aspect ratios, some of the source image's sides or top/bottom are cropped so there are no empty gaps.

You can choose another fitting mode globally in `config.json` or for one card in `CardSettings.json`:

| `fit_mode` | What it does | Result |
|---|---|---|
| `cover` | Scales proportionally until the whole artwork window is filled. | Default. May crop the sides or top/bottom, but does not distort the art. |
| `contain` | Scales proportionally until the entire source image is visible. | Shows all of the image, but may leave empty padding inside the artwork window. |
| `stretch` | Resizes the image to exactly the artwork-window width and height. | Fills the window without cropping, but can distort the image's proportions. |

For most card artwork, keep `cover` selected. Use `contain` when showing the entire source image is more important than filling every pixel of the window. Use `stretch` only when distortion is acceptable.

### Full-card scans versus artwork-only images

`source_mode` defaults to `auto`. It detects common full Yu-Gi-Oh!-style card scans using the configured image dimensions and aspect ratio. When a full-card scan is detected, the generator first crops out the card's picture area using `full_card.crop_normalized`, then fits that picture into `art_rect`.

- `auto`: Detects common full-card scans and crops their picture area; otherwise treats the file as artwork-only.
- `full_card`: Always treats the source as a full-card scan and uses the configured full-card crop.
- `art`: Treats the entire source image as artwork and does not apply the full-card scan crop.

If automatic detection does not suit a particular image, set `source_mode` for that card in `CardSettings.json`. You can also give one card its own `full_card_crop` or `source_crop` when its crop area differs from the global settings.

## Project layout

| Folder / file | Purpose |
|---|---|
| `CardArts/` | Source card artwork collection. |
| `CardSettings.json` | Full per-card frame, crop, offset, and output settings. |
| `CardSettings/` | Optional legacy per-card settings folder retained for compatibility. New settings normally belong in the root `CardSettings.json`. |
| `Frames/` | Transparent frame PNGs. |
| `FinishedArt/` | Local output folder when selected in `config.json`. |
| `config.json` | Global settings, including output destination and sizes. |
| `generate_cards.py` | Main generator. |
| `generate.bat` | Runs the generator. |
| `setup_and_generate.bat` | Windows: checks Python, installs Pillow if needed, then generates the art. |
| `generate.sh` | Linux/macOS: creates a local virtual environment if needed, installs Pillow, then generates the art. |
| `.gitignore` | Excludes local Python environments, caches, and generated previews. |
| `requirements.txt` | Python dependencies. |
| `README.md` | This guide. |

## CardSettings.json examples

A setting key must match the source image filename without its extension. Matching is case-insensitive and ignores spaces, underscores, and hyphens.

| Card type / example | Setting to add to `CardSettings.json` |
|---|---|
| **Normal / default** | No `frame` setting is needed. The generator uses `NormalFrame.png` from `config.json`. The Gaia example also uses `"art_offset": [0, 10]`. |
| **Spell** | `"frame": "SpellFrame.png"` |
| **Fusion** | `"frame": "FusionFrame.png"` |
| **Xyz** | `"frame": "XyzFrame.png"` and, when needed, an `output_name` matching the in-game texture name. |

Example individual entries:

- Gaia: `"GaiaTheFierceKnight": {"art_offset": [0, 10]}`
- Spell: `"SpellbookOfSecrets": {"frame": "SpellFrame.png"}`
- Fusion: `"GreatKingMagnus": {"frame": "FusionFrame.png"}`
- Xyz: `"MechBeastAeroboros": {"frame": "XyzFrame.png", "output_name": "SuperQuantMechBeastAeroboros.png"}`

If the in-game texture name differs from the source artwork filename, set `output_name` to the required PNG filename. For example, a source named `MechBeastAeroboros.jpg` can generate `SuperQuantMechBeastAeroboros.png`.

Only include per-card values that differ from the global settings unless an explicit override is needed.

## Per-card options

| Setting | Purpose |
|---|---|
| `frame` | Frame PNG from `Frames/`. Omitted means use the configured default frame. |
| `art_offset` | `[x, y]` artwork shift in output pixels. Positive X moves the visible art right; positive Y moves it down. |
| `focal_point` | `[x, y]` crop focus from `0.0` to `1.0`; default is `[0.5, 0.5]` (center). |
| `fit_mode` | `cover`, `contain`, or `stretch`; controls how the source image is fitted into the artwork window. |
| `source_mode` | `auto`, `art`, or `full_card`; controls full-card scan detection. |
| `source_crop` | Optional custom normalized source crop: `[left, top, right, bottom]`, each from `0.0` to `1.0`. |
| `full_card_crop` | Optional crop used when the source is a full-card scan instead of an artwork-only image. |
| `output_name` | Optional output PNG filename, useful when the source and registered card names differ. |
| `canvas_size` | Optional `[width, height]` override for one card's finished texture. The selected frame must match it. |
| `art_rect` | Optional artwork window `[x, y, width, height]` override for one card. |

## How artwork offsets work

`art_offset` is measured in output pixels and changes which part of the fitted image is visible while keeping the artwork window filled. `[0, 10]` moves the visible artwork down by 10 pixels; `[0, -10]` moves it up by 10 pixels.

With the default `cover` mode, the generator adjusts the crop position. If the source image does not have enough extra pixels to support the requested shift, it increases the scale only as much as needed to make room for the offset. This keeps the artwork window filled instead of silently clamping the shift or leaving transparent edges. Larger offsets can therefore zoom the art in farther.

Try small changes (for example, 2–5 pixels) and compare the generated result. The included `GaiaTheFierceKnight` source is a full-card scan and can be used to examine full-card crop and offset behavior.

## Global configuration

Open `config.json` to change settings used by all cards:

- `card_art_dir`: source image folder (default `CardArts`).
- `frame_dir`: transparent frame folder (default `Frames`).
- `card_settings_file`: per-card JSON file (default `CardSettings.json`).
- `output_dir`: destination for generated textures. This can be a relative path or an absolute path.
- `preview_dir`: optional destination for extra previews when `--previews` is used.
- `canvas_size`: output texture size (default `[135, 180]`).
- `art_rect`: artwork window (default `[12, 18, 112, 76]`).
- `default_frame`: frame used when a card has no frame override (default `NormalFrame.png`).
- `fit_mode`, `focal_point`, `source_mode`, and `full_card`: global image fitting and full-card scan detection settings.
- `resize_frame_if_needed`: whether the generator may resize a frame that does not match the canvas. Leave this `false` unless stretching a frame is intentional.
- `art_offset`: default artwork offset for cards without an override.

### Choosing the output folder

Paths in `config.json` are resolved relative to the folder containing `config.json`. You can use an absolute path to make the generator always write to your Terraria mod's art folder, even when the generator itself is stored somewhere else.

For example, set `output_dir` to: `~/Documents/My Games/Terraria/tModLoader/ModSources/TerraTCGNaturiumAddOn/Assets/Cards`.

The `~` expands to the current user's home directory on Windows, Linux, or macOS. You can also use an absolute path such as `D:/Games/tModLoader/ModSources/TerraTCGNaturiumAddOn/Assets/Cards` on Windows, `/home/yourname/.local/share/Terraria/tModLoader/ModSources/TerraTCGNaturiumAddOn/Assets/Cards` on Linux, or `/Users/yourname/Library/Application Support/Terraria/tModLoader/ModSources/TerraTCGNaturiumAddOn/Assets/Cards` on macOS. Use the actual location of your tModLoader installation. Forward slashes are easiest in JSON; if you use Windows backslashes, escape them as `\\`.

The output folder is created automatically. The generator does not need to be stored inside `ModSources`—it can stay on the Desktop or anywhere else, as long as `output_dir` points to the desired destination.

The current `config.json` is set to `../TerraTCGNaturiumAddOn/Assets/Cards`, which is useful when the generator folder sits next to the add-on folder. Change it to an absolute path if your folders are arranged differently.

## Frame files

Frame PNGs should normally be the same dimensions as `canvas_size` (135 × 180 by default). The picture/artwork window must be transparent. The generator draws the artwork first and composites the frame over it, so opaque frame borders remain visible while the artwork shows through the transparent window.

`NormalFrame.png` is the default frame. You do not need to add it to a card's settings unless you specifically want an explicit override. Other PNGs in `Frames/` are optional frame choices, such as `SpellFrame.png`, `FusionFrame.png`, and `XyzFrame.png`.

## Running from the command line

Run these commands from the generator's project folder:

| Task | Windows command | Linux/macOS command |
|---|---|---|
| Generate into `config.json`'s `output_dir`, replacing existing PNGs | `py -3 generate_cards.py --overwrite` | `python3 generate_cards.py --overwrite` |
| Also save duplicate previews in the configured preview folder | `py -3 generate_cards.py --overwrite --previews` | `python3 generate_cards.py --overwrite --previews` |
| Run internal image/crop regression tests | `py -3 generate_cards.py --self-test` | `python3 generate_cards.py --self-test` |
| Use another config file | `py -3 generate_cards.py --config "D:/MyConfig/cardgen.json" --overwrite` | `python3 generate_cards.py --config "/home/user/MyConfig/cardgen.json" --overwrite` |

Useful options:

- `--overwrite`: replace output files that already exist.
- `--previews`: save an additional copy in the configured `preview_dir`.
- `--self-test`: run temporary tests without using or changing your card images.
- `--config PATH`: use a different config file.

## Troubleshooting

- **A card uses the Normal frame:** Check that its `CardSettings.json` key matches the source image filename stem and that its `frame` value is spelled correctly. If no frame is set, the configured default is used.
- **Artwork does not fill the frame window:** Check `art_rect` and `fit_mode`. `cover` is the default and fills the window automatically; `contain` can leave padding by design.
- **An artwork offset appears not to work:** Check that the per-card settings key matches the actual source filename. The generator prints the matched key and offset. The `cover` fitting logic expands the crop when needed to honor larger offsets.
- **The generated file has the wrong name:** Use `output_name` in that card's settings, including the `.png` extension.
- **A frame-size error appears:** Resize the frame to match `canvas_size`, or set `resize_frame_if_needed` to `true` only if resizing the frame is intentional.
- **The output goes to the wrong folder:** Check `output_dir` in `config.json`. Relative paths are based on the config file's location; use an absolute path or the `~/Documents/...` form to target a specific folder.
- **Pillow is missing:** Run `setup_and_generate.bat` on Windows or `./generate.sh` on Linux/macOS. You can also install `requirements.txt` manually as shown in Requirements.
- **`generate.sh` says permission denied:** Run `chmod +x generate.sh` once, then run `./generate.sh`. Alternatively, run it with `bash generate.sh`.
- **Python virtual environment creation fails:** Install the Python `venv` component for your distribution, or install Pillow into an existing Python environment and run `python3 generate_cards.py --overwrite --previews`.
