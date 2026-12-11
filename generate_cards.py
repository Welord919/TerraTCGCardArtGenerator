#!/usr/bin/env python3
"""Generate TerraTCG card textures by compositing art under transparent card frames.

Drop source art into CardArts/<CardName>.png and put frame PNGs in Frames/.
Per-card options are stored together in the root CardSettings.json file.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageOps, ImageStat
except ImportError:  # Friendly message for first-time setup.
    print("Pillow is missing. Run setup_and_generate.bat (Windows), generate.sh (Linux/macOS), or install requirements.txt.")
    raise SystemExit(2)

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


def load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object.")
    return data


def resolve_under_root(value: str, base_dir: Path, default: Path) -> Path:
    if not value:
        return default.resolve()
    path = Path(value).expanduser()
    return path.resolve() if path.is_absolute() else (base_dir / path).resolve()


def resolve_output_dir(config: dict[str, Any], config_root: Path) -> tuple[Path, bool]:
    """Resolve the output destination without creating user-configured paths.

    A missing, null, or blank output_dir uses the local FinishedArt folder.
    Any explicitly configured path must already exist and be a directory.
    The boolean result indicates whether the default FinishedArt folder is in use.
    """
    raw_value = config.get("output_dir")
    if raw_value is None or (isinstance(raw_value, str) and not raw_value.strip()):
        return (config_root / "FinishedArt").resolve(), True

    if not isinstance(raw_value, str):
        raise ValueError("config.json 'output_dir' must be a path string, null, or an empty string.")

    output_dir = resolve_under_root(raw_value.strip(), config_root, config_root / "FinishedArt")
    if not output_dir.exists():
        raise FileNotFoundError(
            f"The configured output_dir does not exist: {output_dir}\n"
            "No card art was generated and no output folders were created.\n"
            "Create the destination folder yourself, correct the path in config.json, "
            "or leave output_dir blank to use FinishedArt/ instead."
        )
    if not output_dir.is_dir():
        raise NotADirectoryError(
            f"The configured output_dir is not a folder: {output_dir}\n"
            "No card art was generated. Set output_dir to an existing folder or leave it blank."
        )
    return output_dir, False


def normalized_crop(image: Image.Image, crop: list[float], label: str) -> Image.Image:
    if not isinstance(crop, list) or len(crop) != 4:
        raise ValueError(f"{label} must be [left, top, right, bottom].")
    left, top, right, bottom = (float(v) for v in crop)
    if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
        raise ValueError(f"{label} values must be normalized 0..1 with right>left and bottom>top.")
    width, height = image.size
    box = (
        max(0, min(width - 1, round(left * width))),
        max(0, min(height - 1, round(top * height))),
        max(1, min(width, round(right * width))),
        max(1, min(height, round(bottom * height))),
    )
    if box[2] <= box[0] or box[3] <= box[1]:
        raise ValueError(f"{label} produces an empty crop for image size {image.size}.")
    return image.crop(box)


def is_likely_full_ygo_card(image: Image.Image, detection: dict[str, Any]) -> bool:
    min_dim = int(detection.get("minimum_dimension", 500))
    expected_ratio = float(detection.get("aspect_ratio", 813 / 1185))
    tolerance = float(detection.get("ratio_tolerance", 0.035))
    width, height = image.size
    if min(width, height) < min_dim or height == 0:
        return False
    ratio = width / height
    return abs(ratio - expected_ratio) <= tolerance


def prepare_source(
    source: Image.Image,
    card_settings: dict[str, Any],
    config: dict[str, Any],
) -> tuple[Image.Image, str]:
    image = source.convert("RGBA")
    mode = str(card_settings.get("source_mode", config.get("source_mode", "auto"))).lower()
    if mode not in {"auto", "full_card", "art"}:
        raise ValueError("source_mode must be 'auto', 'full_card', or 'art'.")

    full_cfg = config.get("full_card", {})
    detection = full_cfg.get("detection", {})
    treat_as_full_card = mode == "full_card" or (
        mode == "auto" and is_likely_full_ygo_card(image, detection)
    )

    # A per-card crop overrides the global Yu-Gi-Oh! art-window crop.
    explicit_crop = card_settings.get("source_crop")
    if explicit_crop is not None:
        image = normalized_crop(image, explicit_crop, "source_crop")
        return image, "custom crop"

    if treat_as_full_card:
        crop = card_settings.get("full_card_crop", full_cfg.get("crop_normalized"))
        if crop is None:
            raise ValueError("Full-card input detected, but full_card.crop_normalized is not configured.")
        image = normalized_crop(image, crop, "full_card_crop")
        return image, "full-card artwork crop"

    return image, "art image"


def resize_to_box(
    image: Image.Image,
    target_size: tuple[int, int],
    fit_mode: str,
    focal_point: list[float] | tuple[float, float],
    background: tuple[int, int, int, int] = (0, 0, 0, 0),
    crop_offset_pixels: list[float] | tuple[float, float] = (0, 0),
) -> Image.Image:
    target_w, target_h = target_size
    fit_mode = fit_mode.lower()
    if fit_mode not in {"cover", "contain", "stretch"}:
        raise ValueError("fit_mode must be 'cover', 'contain', or 'stretch'.")
    if len(focal_point) != 2:
        raise ValueError("focal_point must be [x, y], normalized 0..1.")
    if not isinstance(crop_offset_pixels, (list, tuple)) or len(crop_offset_pixels) != 2:
        raise ValueError("crop_offset_pixels must be [x, y] pixel offsets.")
    offset_x, offset_y = (int(round(float(value))) for value in crop_offset_pixels)
    fx, fy = float(focal_point[0]), float(focal_point[1])
    if not (0 <= fx <= 1 and 0 <= fy <= 1):
        raise ValueError("focal_point values must be between 0 and 1.")

    image = image.convert("RGBA")
    if fit_mode == "stretch":
        return image.resize((target_w, target_h), Image.Resampling.LANCZOS)

    src_w, src_h = image.size
    if fit_mode == "cover":
        scale = max(target_w / src_w, target_h / src_h)
        resized_w = max(target_w, round(src_w * scale))
        resized_h = max(target_h, round(src_h * scale))
        resized = image.resize((resized_w, resized_h), Image.Resampling.LANCZOS)
        max_x = resized_w - target_w
        max_y = resized_h - target_h

        # art_offset is a crop-origin adjustment, not a post-crop translation.
        # Positive X/Y moves the visible artwork right/down by sampling from
        # farther left/up in the scaled source image. This keeps the art window
        # completely filled and reveals the actual pixels that were previously
        # clipped before an offset could be applied.
        left = max(0, min(max_x, round(max_x * fx) - offset_x))
        top = max(0, min(max_y, round(max_y * fy) - offset_y))
        return resized.crop((left, top, left + target_w, top + target_h))

    # contain: preserve the entire image and leave transparent padding around it.
    scale = min(target_w / src_w, target_h / src_h)
    resized_w = max(1, round(src_w * scale))
    resized_h = max(1, round(src_h * scale))
    resized = image.resize((resized_w, resized_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (target_w, target_h), background)
    left = (target_w - resized_w) // 2
    top = (target_h - resized_h) // 2
    canvas.alpha_composite(resized, (left, top))
    return canvas


def apply_art_offset(
    image: Image.Image,
    offset: list[float] | tuple[float, float],
    label: str = "art_offset",
) -> Image.Image:
    """Legacy post-resize shift used by contain/stretch modes.

    Cover mode applies art_offset as a crop-origin change in resize_to_box,
    preserving a fully populated art window instead of creating blank edges.
    """
    if not isinstance(offset, (list, tuple)) or len(offset) != 2:
        raise ValueError(f"{label} must be [x, y] pixel offsets.")

    dx, dy = (int(round(float(value))) for value in offset)
    if dx == 0 and dy == 0:
        return image

    shifted = Image.new("RGBA", image.size, (0, 0, 0, 0))
    shifted.alpha_composite(image.convert("RGBA"), (dx, dy))
    return shifted


def load_all_card_settings(settings_path: Path) -> dict[str, dict[str, Any]]:
    """Load every card's settings from one central JSON file.

    Expected shape:
      {
        "HarpieLady": {"frame": "NormalFrame.png", ...},
        "PotOfGreed": {"frame": "SpellFrame.png", ...}
      }
    """
    if not settings_path.exists():
        print(f"Card settings file not found: {settings_path}. Using global defaults for every card.")
        return {}

    data = load_json(settings_path)
    # Also accept an optional {"cards": {...}} wrapper for users who prefer it.
    cards = data.get("cards", data)
    if not isinstance(cards, dict):
        raise ValueError(f"{settings_path} must contain a JSON object keyed by card filename/stem.")

    result: dict[str, dict[str, Any]] = {}
    for card_name, settings in cards.items():
        if not isinstance(settings, dict):
            raise ValueError(
                f"Settings for '{card_name}' in {settings_path} must be a JSON object."
            )
        result[str(card_name)] = settings
    return result


# Some source images may use slightly different capitalization or separators.
# This alias also covers the earlier PotofGreend spelling used in the setup discussion.
CARD_NAME_ALIASES = {
    "potofgreend": "potofgreed",
}

def normalize_card_name(value: str) -> str:
    """Normalize a card filename/settings key for tolerant matching."""
    return "".join(ch for ch in str(value).casefold() if ch.isalnum())

def canonical_card_name(value: str) -> str:
    normalized = normalize_card_name(value)
    return CARD_NAME_ALIASES.get(normalized, normalized)

def load_card_settings(
    all_settings: dict[str, dict[str, Any]],
    card_name: str,
    legacy_settings_dir: Path | None = None,
) -> dict[str, Any]:
    """Get settings by exact, case-insensitive, or normalized card name.

    Central CardSettings.json entries match source image stems even when capitalization,
    spaces, underscores, or hyphens differ. The historical PotofGreend spelling is aliased
    to PotOfGreed. Legacy per-card JSON files remain a fallback.
    """
    if card_name in all_settings:
        print(f"  SETTINGS: exact match for '{card_name}'")
        matched = dict(all_settings[card_name])
        matched["_matched_card_key"] = card_name
        return matched

    wanted = canonical_card_name(card_name)
    matches = [
        (key, value) for key, value in all_settings.items()
        if canonical_card_name(key) == wanted
    ]
    if len(matches) == 1:
        matched_name, matched_settings = matches[0]
        print(f"  SETTINGS: '{card_name}' matched entry '{matched_name}'")
        matched = dict(matched_settings)
        matched["_matched_card_key"] = matched_name
        return matched
    if len(matches) > 1:
        names = ", ".join(key for key, _ in matches)
        raise ValueError(
            f"More than one CardSettings.json entry matches '{card_name}': {names}. "
            "Keep only one matching entry."
        )

    if legacy_settings_dir is not None:
        # Also try case-insensitive legacy filenames.
        if legacy_settings_dir.exists():
            legacy_matches = [
                path for path in legacy_settings_dir.glob("*.json")
                if canonical_card_name(path.stem) == wanted
            ]
            if len(legacy_matches) == 1:
                legacy_path = legacy_matches[0]
                print(
                    f"  NOTE {legacy_path.name}: using legacy per-card settings. "
                    "Move this entry into CardSettings.json when convenient."
                )
                legacy_settings = load_json(legacy_path)
                legacy_settings["_matched_card_key"] = card_name
                return legacy_settings

    print(
        f"  WARNING: no CardSettings.json entry matched source '{card_name}'. "
        "Using config.json defaults (including its default_frame)."
    )
    return {}


def warn_unmatched_card_settings(
    art_files: list[Path], all_settings: dict[str, dict[str, Any]]
) -> None:
    """Warn about settings keys that do not match any source artwork filename.

    This catches silent fallbacks caused by using a registered card name when
    the CardArts file has a different stem (for example, MechBeastGrampulse).
    """
    available_names = {canonical_card_name(path.stem) for path in art_files}
    for setting_name in sorted(all_settings, key=str.casefold):
        if canonical_card_name(setting_name) not in available_names:
            print(
                f"  WARNING: CardSettings entry '{setting_name}' does not match "
                "any CardArts filename and will not be applied. Match the entry "
                "to the source image name (without its extension)."
            )


def choose_frame_name(card_settings: dict[str, Any], config: dict[str, Any]) -> str:
    return str(card_settings.get("frame", config.get("default_frame", "NormalFrame.png")))


def frame_path_for(frame_dir: Path, frame_name: str) -> Path:
    path = Path(frame_name)
    if path.suffix == "":
        path = path.with_suffix(".png")
    return path if path.is_absolute() else frame_dir / path


def generate_one(
    art_path: Path,
    config: dict[str, Any],
    all_card_settings: dict[str, dict[str, Any]],
    legacy_settings_dir: Path | None,
    frame_dir: Path,
    output_dir: Path,
    preview_dir: Path | None,
    overwrite: bool,
) -> Path:
    card_name = art_path.stem
    card_settings = load_card_settings(
        all_card_settings, card_name, legacy_settings_dir
    )

    canvas_size = card_settings.get("canvas_size", config.get("canvas_size", [135, 180]))
    if not isinstance(canvas_size, list) or len(canvas_size) != 2:
        raise ValueError("canvas_size must be [width, height].")
    canvas_w, canvas_h = int(canvas_size[0]), int(canvas_size[1])
    if canvas_w <= 0 or canvas_h <= 0:
        raise ValueError("canvas_size dimensions must be positive.")

    rect = card_settings.get("art_rect", config.get("art_rect", [12, 18, 112, 76]))
    if not isinstance(rect, list) or len(rect) != 4:
        raise ValueError("art_rect must be [x, y, width, height].")
    x, y, art_w, art_h = (int(v) for v in rect)
    if x < 0 or y < 0 or art_w <= 0 or art_h <= 0 or x + art_w > canvas_w or y + art_h > canvas_h:
        raise ValueError(f"art_rect {rect} does not fit canvas_size {canvas_size}.")

    # Use the canonical settings key for the output texture name when the source
    # artwork filename differs only by case/separators or a supported alias.
    output_stem = str(card_settings.get("_matched_card_key", card_name))
    output_name = str(card_settings.get("output_name", f"{output_stem}{config.get('output_suffix', '')}.png"))
    if not output_name.lower().endswith(".png"):
        output_name += ".png"
    output_path = output_dir / output_name
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Output already exists (use --overwrite to replace): {output_path}")

    frame_name = choose_frame_name(card_settings, config)
    frame_path = frame_path_for(frame_dir, frame_name)
    if not frame_path.exists():
        raise FileNotFoundError(
            f"Frame '{frame_name}' was not found at {frame_path}. Put your transparent frame PNG in Frames/."
        )

    with Image.open(art_path) as opened_art:
        source = opened_art.copy()
    prepared, source_description = prepare_source(source, card_settings, config)

    fit_mode = str(card_settings.get("fit_mode", config.get("fit_mode", "cover")))
    focal = card_settings.get("focal_point", config.get("focal_point", [0.5, 0.5]))
    # For cover mode, art_offset changes the crop origin in the scaled source
    # image. For example, [0, 8] samples 8 pixels higher so the artwork appears
    # 8 pixels lower while the top of the art window is filled with real art,
    # not transparent padding. Contain/stretch retain the legacy visual shift.
    art_offset = card_settings.get("art_offset", config.get("art_offset", [0, 0]))
    if fit_mode.lower() == "cover":
        art_tile = resize_to_box(
            prepared, (art_w, art_h), fit_mode, focal,
            crop_offset_pixels=art_offset,
        )
    else:
        art_tile = resize_to_box(prepared, (art_w, art_h), fit_mode, focal)
        art_tile = apply_art_offset(art_tile, art_offset)

    with Image.open(frame_path) as opened_frame:
        frame = opened_frame.convert("RGBA")
    if frame.size != (canvas_w, canvas_h):
        if bool(config.get("resize_frame_if_needed", False)):
            frame = frame.resize((canvas_w, canvas_h), Image.Resampling.LANCZOS)
        else:
            raise ValueError(
                f"Frame {frame_path.name} is {frame.size}; expected {(canvas_w, canvas_h)}. "
                "Set resize_frame_if_needed=true only if resizing the frame is intentional."
            )

    # Art first, transparent frame on top so its border and details remain visible.
    result = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    result.alpha_composite(art_tile, (x, y))
    result.alpha_composite(frame, (0, 0))

    # Warn if the selected picture window is mostly opaque in the frame.
    alpha_crop = frame.getchannel("A").crop((x, y, x + art_w, y + art_h))
    alpha_mean = ImageStat.Stat(alpha_crop).mean[0]
    if alpha_mean > 40:
        print(
            f"  WARNING: {frame_path.name} has average alpha {alpha_mean:.0f}/255 inside the art window. "
            "Make sure the picture window is transparent where artwork should show through."
        )

    if not output_dir.is_dir():
        raise FileNotFoundError(f"Output folder does not exist: {output_dir}")
    result.save(output_path, format="PNG", optimize=True)

    if preview_dir is not None:
        preview_dir.mkdir(parents=True, exist_ok=True)
        preview_path = preview_dir / output_name
        result.save(preview_path, format="PNG", optimize=True)

    print(
        f"  OK  {art_path.name} -> {output_path.name} | {source.size[0]}x{source.size[1]} "
        f"({source_description}) -> {art_w}x{art_h} [{fit_mode}] | frame: {frame_path.name}"
    )
    return output_path


def run_self_test() -> None:
    """Exercise crop, fit, under-frame compositing, and dimensions without user assets."""
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as temp:
        root = Path(temp)
        frame_dir = root / "Frames"
        art_dir = root / "CardArts"
        settings_file = root / "CardSettings.json"
        output_dir = root / "out"
        output_dir.mkdir(parents=True, exist_ok=True)

        # Output path behavior: absent/blank paths select FinishedArt; an
        # explicitly configured missing path must fail without creating it.
        default_output, is_default = resolve_output_dir({}, root)
        assert default_output == (root / "FinishedArt").resolve() and is_default
        blank_output, blank_is_default = resolve_output_dir({"output_dir": "  "}, root)
        assert blank_output == default_output and blank_is_default
        configured_output = root / "existing-output"
        configured_output.mkdir()
        resolved_output, configured_is_default = resolve_output_dir(
            {"output_dir": str(configured_output)}, root
        )
        assert resolved_output == configured_output.resolve() and not configured_is_default
        missing_output = root / "must-not-be-created"
        try:
            resolve_output_dir({"output_dir": str(missing_output)}, root)
        except FileNotFoundError:
            pass
        else:
            raise AssertionError("A missing configured output folder should have failed.")
        assert not missing_output.exists(), "The generator must not create a missing configured output folder."

        for folder in (frame_dir, art_dir):
            folder.mkdir(parents=True, exist_ok=True)

        # Synthetic frame: opaque outside, transparent artwork window.
        # The new art window begins at (12, 18) and includes (123, 93).
        frame = Image.new("RGBA", (135, 180), (30, 50, 80, 255))
        for yy in range(18, 94):
            for xx in range(12, 124):
                frame.putpixel((xx, yy), (0, 0, 0, 0))
        frame.save(frame_dir / "NormalFrame.png")

        # Exercise both standard 813x1185 and compact 268x391 full-card scans.
        full_card_crop = [0.117, 0.182, 0.884, 0.705]

        cfg = {
            "canvas_size": [135, 180],
            # [x, y, width, height]; last included art pixel is (123, 93).
            "art_rect": [12, 18, 112, 76],
            "default_frame": "NormalFrame.png",
            "source_mode": "auto",
            "full_card": {
                "crop_normalized": full_card_crop,
                "detection": {
                    "minimum_dimension": 250,
                    "aspect_ratio": 813 / 1185,
                    "ratio_tolerance": 0.035,
                },
            },
            "fit_mode": "cover",
            "focal_point": [0.5, 0.5],
            "output_suffix": "",
            "resize_frame_if_needed": False,
        }

        for width, height in ((813, 1185), (268, 391)):
            full_card = Image.new("RGBA", (width, height), (210, 190, 120, 255))
            crop_px = (
                round(full_card_crop[0] * width), round(full_card_crop[1] * height),
                round(full_card_crop[2] * width), round(full_card_crop[3] * height),
            )
            for yy in range(crop_px[1], crop_px[3]):
                for xx in range(crop_px[0], crop_px[2]):
                    full_card.putpixel((xx, yy), (180, 40, 60, 255))

            input_name = f"SelfTest_{width}x{height}.png"
            full_card.save(art_dir / input_name)
            out = generate_one(
                art_dir / input_name, cfg, {}, root / "CardSettings",
                frame_dir, output_dir, None, True
            )
            with Image.open(out) as generated:
                assert generated.size == (135, 180), generated.size
                assert generated.getpixel((0, 0))[3] == 255
                assert generated.getpixel((20, 25))[3] == 255
                # Picture window now includes the newly filled left/top edges
                # and retains the same lower-right pixel (123, 93).
                assert generated.getpixel((12, 18))[3] == 255
                assert generated.getpixel((123, 93))[3] == 255
                # Immediately outside the art window, the opaque frame remains.
                assert generated.getpixel((11, 18))[3] == 255
                assert generated.getpixel((12, 17))[3] == 255
                assert generated.getpixel((124, 94))[3] == 255

        assert is_likely_full_ygo_card(Image.new("RGBA", (268, 391)), cfg["full_card"]["detection"])
        assert is_likely_full_ygo_card(Image.new("RGBA", (813, 1185)), cfg["full_card"]["detection"])

        # Regression: settings keys use the actual source-art stem, while
        # output_name maps to the registered in-game texture name.
        xyz_settings = {
            "MechBeastGrampulse": {
                "frame": "XyzFrame.png",
                "output_name": "SuperQuantMechBeastGrampulse.png",
            }
        }
        matched_xyz = load_card_settings(xyz_settings, "MechBeastGrampulse")
        assert choose_frame_name(matched_xyz, cfg) == "XyzFrame.png"
        assert matched_xyz.get("output_name") == "SuperQuantMechBeastGrampulse.png"

        # A positive Y art offset must reveal real pixels from higher in the
        # scaled source crop, with no transparent strip at the top of the art.
        offset_source = Image.new("RGBA", (12, 32))
        for yy in range(32):
            for xx in range(12):
                offset_source.putpixel((xx, yy), (yy, 0, 0, 255))
        base_tile = resize_to_box(
            offset_source, (12, 12), "cover", [0.5, 0.5]
        )
        shifted_tile = resize_to_box(
            offset_source, (12, 12), "cover", [0.5, 0.5],
            crop_offset_pixels=[0, 8],
        )
        assert base_tile.getpixel((5, 0))[0] == 10
        assert shifted_tile.getpixel((5, 0))[0] == 2
        assert shifted_tile.getpixel((5, 0))[3] == 255
        assert shifted_tile.size == (12, 12)
        print("Self-test passed for both full-card sizes and crop-origin artwork offsets.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate framed TerraTCG card PNGs from source artwork.")
    parser.add_argument("--config", default=str(CONFIG_PATH), help="Path to config.json")
    parser.add_argument("--overwrite", action="store_true", help="Replace generated PNGs that already exist.")
    parser.add_argument("--previews", action="store_true", help="Also save a copy in the generator's Previews folder.")
    parser.add_argument("--self-test", action="store_true", help="Run a test using temporary sample images.")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0

    config_path = Path(args.config).expanduser().resolve()
    if not config_path.exists():
        print(f"Config file not found: {config_path}", file=sys.stderr)
        return 2

    try:
        config = load_json(config_path)
        root = config_path.parent
        art_dir = resolve_under_root(config.get("card_art_dir", "CardArts"), root, root / "CardArts")
        frame_dir = resolve_under_root(config.get("frame_dir", "Frames"), root, root / "Frames")
        settings_file = resolve_under_root(
            config.get("card_settings_file", "CardSettings.json"), root, root / "CardSettings.json"
        )
        all_card_settings: dict[str, dict[str, Any]] = {}
        # Read both locations for compatibility with users who put the central
        # file in the pre-existing CardSettings/ folder. The nested file wins
        # on duplicate keys because it is usually the file the user just edited.
        if settings_file.exists():
            root_settings = load_all_card_settings(settings_file)
            all_card_settings.update(root_settings)
            print(f"Loaded {len(root_settings)} card setting(s) from: {settings_file}")
        else:
            print(f"Primary CardSettings.json not found at {settings_file}")
        nested_settings_file = root / "CardSettings" / "CardSettings.json"
        if nested_settings_file.exists() and nested_settings_file.resolve() != settings_file.resolve():
            nested_settings = load_all_card_settings(nested_settings_file)
            all_card_settings.update(nested_settings)  # nested file takes precedence
            print(f"Loaded {len(nested_settings)} card setting(s) from: {nested_settings_file}")
        print(f"Total active per-card settings: {len(all_card_settings)}")
        try:
            output_dir, use_default_output = resolve_output_dir(config, root)
        except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
            print(f"Output path error: {exc}", file=sys.stderr)
            return 2
        preview_dir = (root / config.get("preview_dir", "Previews")) if args.previews else None

        if not art_dir.exists():
            print(f"Card art folder not found: {art_dir}", file=sys.stderr)
            return 2
        art_files = sorted(p for p in art_dir.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS)
        if not art_files:
            print(f"No source images found in {art_dir}")
            print("Drop an image such as CardArts/HarpieLady.png into that folder, then run again.")
            return 0

        if use_default_output:
            try:
                output_dir.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                print(f"Could not create the default FinishedArt folder at {output_dir}: {exc}", file=sys.stderr)
                return 2
            if not output_dir.is_dir():
                print(f"The default FinishedArt destination is not a folder: {output_dir}", file=sys.stderr)
                return 2

        warn_unmatched_card_settings(art_files, all_card_settings)
        print(f"Found {len(art_files)} source image(s). Output: {output_dir}")
        successes, failures = 0, 0
        for art_path in art_files:
            try:
                generate_one(
                    art_path, config, all_card_settings, root / "CardSettings",
                    frame_dir, output_dir, preview_dir, args.overwrite
                )
                successes += 1
            except Exception as exc:
                failures += 1
                print(f"  ERROR {art_path.name}: {exc}", file=sys.stderr)

        print(f"\nFinished: {successes} generated, {failures} failed.")
        if failures:
            print("Fix the errors above and run the generator again.")
            return 1
        return 0
    except Exception as exc:
        print(f"Generator error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
