"""Drive one disposable X11 terminal window and retain its independent raster."""
import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path


def run(argv):
    return subprocess.run(argv, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, timeout=5)


def window_geometry(window):
    result = run(["xdotool", "getwindowgeometry", "--shell", window]).stdout
    values = {}
    for line in result.splitlines():
        key, separator, value = line.partition("=")
        if separator and key in ("X", "Y", "WIDTH", "HEIGHT"):
            values[key.lower()] = int(value)
    return values


def inspect_image(path):
    from PIL import Image

    with Image.open(path) as image:
        rgb = image.convert("RGB")
        counts = {"background_rgb_1b4d73": 0, "foreground_rgb_fabe46": 0}
        for color in rgb.getdata():
            if color == (27, 77, 115):
                counts["background_rgb_1b4d73"] += 1
            elif color == (250, 190, 70):
                counts["foreground_rgb_fabe46"] += 1
        return {"width": rgb.width, "height": rgb.height, "pixel_counts": counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window", required=True, help="transient X window id (not retained)")
    parser.add_argument("--title", required=True, help="controlled title expected on the target")
    parser.add_argument("--screenshot", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--resize-width", type=int, default=1100)
    parser.add_argument("--resize-height", type=int, default=700)
    args = parser.parse_args()
    start = time.monotonic_ns()
    screenshot_error = None
    resize_error = None
    input_error = None
    try:
        names = run(["xdotool", "getwindowname", args.window]).stdout.strip()
        matched = names == args.title
        before = window_geometry(args.window)
    except Exception as error:
        matched = False
        before = None
        screenshot_error = type(error).__name__
    image = None
    screenshot_sha256 = None
    if matched:
        try:
            args.screenshot.parent.mkdir(parents=True, exist_ok=True)
            run(["import", "-window", args.window, str(args.screenshot)])
            image = inspect_image(args.screenshot)
            screenshot_sha256 = hashlib.sha256(args.screenshot.read_bytes()).hexdigest()
        except Exception as error:
            screenshot_error = type(error).__name__
    resize_started = time.monotonic_ns()
    if matched:
        try:
            run(["xdotool", "windowfocus", "--sync", args.window])
            run(["xdotool", "windowsize", args.window,
                 str(args.resize_width), str(args.resize_height)])
            after = window_geometry(args.window)
        except Exception as error:
            after = None
            resize_error = type(error).__name__
    else:
        after = None
    resize_finished = time.monotonic_ns()
    key_sent = None
    if matched and resize_error is None:
        try:
            key_sent = time.monotonic_ns()
            run(["xdotool", "key", "--clearmodifiers", "x"])
        except Exception as error:
            input_error = type(error).__name__
    record = {
        "title_matched": matched,
        "window_visible": matched,
        "window_dimensions_before": before,
        "window_dimensions_after": after,
        "screenshot": {
            "status": "captured" if image is not None else "failed_setup",
            "sha256": screenshot_sha256,
            "image": str(args.screenshot.name),
            "dimensions": image,
            "failure": screenshot_error,
        },
        "resize": {
            "status": "observed" if before and after and
                      (before.get("width"), before.get("height")) !=
                      (after.get("width"), after.get("height")) else
                      "unchanged" if before and after else "failed_setup",
            "requested_width": args.resize_width,
            "requested_height": args.resize_height,
            "started_ns": resize_started - start,
            "finished_ns": resize_finished - start,
            "failure": resize_error,
        },
        "ordinary_input": {
            "status": "injected" if key_sent is not None and input_error is None else
                      "failed_setup",
            "stimulus_hex": "78",
            "sent_ns": None if key_sent is None else key_sent - start,
            "failure": input_error,
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0 if matched and image is not None and input_error is None and resize_error is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
