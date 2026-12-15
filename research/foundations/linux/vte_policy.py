"""Compare OSC 8 and alternate-screen behavior under one VTE property change."""
import argparse
import hashlib
import json
import time
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Vte", "2.91")
from gi.repository import Gdk, Gtk, Pango, Vte


TARGET = "https://example.org/vte-policy"


def pump_until_ready():
    deadline = time.monotonic() + 2
    while Gtk.events_pending() and time.monotonic() < deadline:
        Gtk.main_iteration_do(False)
    time.sleep(0.05)
    while Gtk.events_pending() and time.monotonic() < deadline:
        Gtk.main_iteration_do(False)


def text_now(terminal):
    result = terminal.get_text_format(Vte.Format.TEXT)
    if isinstance(result, bytes):
        return result.decode("utf-8", "replace")
    return str(result)


def screenshot(window, path):
    gdk_window = window.get_window()
    if gdk_window is None:
        raise RuntimeError("window_not_realized")
    width = gdk_window.get_width()
    height = gdk_window.get_height()
    pixbuf = Gdk.pixbuf_get_from_window(gdk_window, 0, 0, width, height)
    if pixbuf is None:
        raise RuntimeError("pixbuf_unavailable")
    pixbuf.savev(str(path), "png", [], [])
    pixels = pixbuf.get_pixels()
    channels = pixbuf.get_n_channels()
    rowstride = pixbuf.get_rowstride()
    counts = {"background_rgb_1b4d73": 0, "foreground_rgb_fabe46": 0}
    for row in range(height):
        for col in range(width):
            offset = row * rowstride + col * channels
            rgb = tuple(pixels[offset:offset + 3])
            if rgb == (27, 77, 115):
                counts["background_rgb_1b4d73"] += 1
            elif rgb == (250, 190, 70):
                counts["foreground_rgb_fabe46"] += 1
    return {"width": width, "height": height, "pixel_counts": counts,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "image": path.name}


def run_policy(allow, screenshot_path):
    window = Gtk.Window(title="C8 VTE property control")
    terminal = Vte.Terminal()
    terminal.set_size(80, 24)
    terminal.set_font(Pango.FontDescription("Monospace 12"))
    terminal.set_allow_hyperlink(allow)
    targets = set()
    terminal.add_events(Gdk.EventMask.POINTER_MOTION_MASK)

    def inspect_pointer(widget, event):
        target = widget.hyperlink_check_event(event)
        if target:
            targets.add(target)
        return False

    terminal.connect("motion-notify-event", inspect_pointer)
    window.add(terminal)
    window.set_default_size(820, 420)
    window.show_all()
    pump_until_ready()

    fixture = (b"\x1b[H\x1b[2J\x1b[48;2;27;77;115m    \x1b[0m "
               b"\x1b[48;2;250;190;70m    \x1b[0m "
               b"\x1b[38;2;250;190;70mC8_FG\x1b[0m\r\n"
               b"\x1b]8;;https://example.org/vte-policy\x1b\\C8LINK\x1b]8;;\x1b\\")
    terminal.feed(fixture)
    pump_until_ready()
    try:
        display = Gdk.Display.get_default()
        pointer = display.get_default_seat().get_pointer()
        _, origin_x, origin_y = terminal.get_window().get_origin()
        for row in range(3):
            for column in range(8):
                pointer.warp(terminal.get_screen(),
                             int(origin_x + terminal.get_char_width() * (column + 0.5)),
                             int(origin_y + terminal.get_char_height() * (row + 0.5)))
                pump_until_ready()
        link_query_status = "observed" if targets else "silent"
        link_query_reason = None
    except (AttributeError, TypeError, RuntimeError) as error:
        link_query_status = "failed_setup"
        link_query_reason = type(error).__name__
    link_text = text_now(terminal)
    html_text = terminal.get_text_format(Vte.Format.HTML) or ""
    visual = screenshot(window, screenshot_path)

    terminal.feed(b"\x1b[H\x1b[2J\x1b[1;1H\x1b[48;2;27;77;115mC8_MAIN\x1b[0m\r\n")
    pump_until_ready()
    main_before = screenshot(window, screenshot_path.with_name(screenshot_path.stem + "-main.png"))
    terminal.feed(b"\x1b[?1049h\x1b[H\x1b[2J\x1b[1;1H\x1b[48;2;250;190;70mC8_ALT\x1b[0m\r\n")
    pump_until_ready()
    alternate = screenshot(window, screenshot_path.with_name(screenshot_path.stem + "-alternate.png"))
    terminal.feed(b"\x1b[?1049l")
    pump_until_ready()
    restored = screenshot(window, screenshot_path.with_name(screenshot_path.stem + "-restored.png"))
    allow_readback = terminal.get_allow_hyperlink()
    window.destroy()
    pump_until_ready()

    return {
        "allow_hyperlink_requested": allow,
        "allow_hyperlink_readback": allow_readback,
        "link_target_at_cell": sorted(targets)[0] if targets else None,
        "link_targets_sampled": sorted(targets),
        "link_query": {"status": link_query_status, "rows_sampled": 3,
                       "columns_sampled": 8, "reason": link_query_reason},
        "link_text_present": "C8LINK" in link_text,
        "html_link_target_present": TARGET in html_text,
        "mode": {
            "stimulus_hex": "1b5b3f31303439681b5b481b5b313b314843385f414c540d0a1b5b3f313034396c",
            "main_before_present": main_before["pixel_counts"]["background_rgb_1b4d73"] > 0,
            "alternate_present": alternate["pixel_counts"]["foreground_rgb_fabe46"] > 0,
            "main_restored_present": restored["pixel_counts"]["background_rgb_1b4d73"] > 0,
            "alternate_absent_after_restore": restored["pixel_counts"]["foreground_rgb_fabe46"] == 0,
            "main_before": main_before,
            "alternate": alternate,
            "restored": restored,
        },
        "appearance": visual,
        "cleanup": {"status": "completed", "window_destroyed": True},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--surfaces", required=True, type=Path)
    args = parser.parse_args()
    args.surfaces.mkdir(parents=True, exist_ok=True)
    results = [
        run_policy(False, args.surfaces / "vte-hyperlinks-disabled.png"),
        run_policy(True, args.surfaces / "vte-hyperlinks-enabled.png"),
    ]
    record = {
        "schema": "promptctl-vte-policy/1",
        "vte_library_version": ".".join(str(value) for value in
                                         (Vte.get_major_version(), Vte.get_minor_version(),
                                          Vte.get_micro_version())),
        "stimulus_target": TARGET,
        "single_changed_property": "allow_hyperlink",
        "runs": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
