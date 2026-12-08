import argparse
import logging
import sys
from time import perf_counter, sleep


VERSION = "1.0.0"


def bounded_int(minimum: int, maximum: int):
    def parse(value: str) -> int:
        number = int(value)
        if not minimum <= number <= maximum:
            raise argparse.ArgumentTypeError(f"expected an integer from {minimum} to {maximum}")
        return number

    return parse


def parse_args():
    parser = argparse.ArgumentParser(description="BlackSmith HIT Bot for Windows")
    parser.add_argument("--version", action="version", version=f"BlackSmith HIT Bot {VERSION}")
    parser.add_argument("--fps", type=bounded_int(30, 240), default=120, help="capture limit (default: 120)")
    parser.add_argument("--interval-ms", type=bounded_int(30, 500), default=215,
                        help="minimum delay between hits (default: 215)")
    parser.add_argument("--capture", choices=("auto", "gdi"), default="auto",
                        help="DXGI with GDI fallback, or desktop capture only (default: auto)")
    parser.add_argument("--dry-run", action="store_true", help="report detections without pressing A or D")
    parser.add_argument("--verbose", action="store_true", help="show capture diagnostics")
    return parser.parse_args()


def run(args) -> None:
    from capture import Capture
    from directkeys import KEY_A, KEY_D, send_key, user32
    from vision import HOT, LANES, LaneProbe, enclosing_bounds
    from win32 import Hotkeys, client_rect, is_game_window, use_physical_pixels

    use_physical_pixels()
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    print(f"BlackSmith HIT Bot {VERSION}", flush=True)
    print("Start the game. With the game in focus, press F8 to start or pause. F9 quits.", flush=True)
    if args.dry_run:
        print("Dry run is active. Detections will be logged without sending input.", flush=True)

    armed = False
    window = None
    game_window = False
    geometry = None
    capture_status = None
    probes = []
    locked = None
    last_seen = 0.0
    last_hit = 0.0
    held_key = None
    release_at = 0.0
    period = 1 / args.fps
    interval = args.interval_ms / 1000

    with Hotkeys() as hotkeys, Capture(args.capture) as capture:
        try:
            while True:
                started = perf_counter()
                foreground = user32.GetForegroundWindow()
                if foreground != window:
                    window = foreground
                    game_window = is_game_window(window)
                    if armed:
                        armed = False
                        print("Paused because the game lost focus. Press F8 in the game to resume.", flush=True)

                for action in hotkeys.read():
                    if action == Hotkeys.QUIT:
                        return
                    if game_window:
                        armed = not armed
                        geometry = None
                        capture_status = None
                        print("Watching for a round..." if armed else "Paused.", flush=True)
                    else:
                        print("Switch to the game before pressing F8.", flush=True)

                if held_key is not None and (not armed or started >= release_at):
                    send_key(held_key, down=False)
                    held_key = None
                if not armed:
                    sleep(0.03)
                    continue

                client = client_rect(window)
                if client is None:
                    sleep(0.03)
                    continue
                if client != geometry:
                    geometry = client
                    width, height = client.right - client.left, client.bottom - client.top
                    probes = [probe for lane in LANES if (probe := LaneProbe.for_client(lane, width, height))]
                    locked = None
                    if probes:
                        capture.configure(enclosing_bounds(probes).translated(client.left, client.top))
                        status = width, height, capture.name
                        if status != capture_status:
                            capture_status = status
                            print(f"Capturing {width} x {height} via {capture.name}.", flush=True)
                if not probes:
                    sleep(0.03)
                    continue

                candidates = [locked] if locked is not None else probes
                region = enclosing_bounds(candidates) if locked is None else locked.bounds
                frame = capture.grab(region.translated(client.left, client.top))
                if frame is not None:
                    for probe in candidates:
                        ingot = probe.read(frame, region)
                        if ingot is None:
                            continue
                        now = perf_counter()
                        last_seen = now
                        if locked is None:
                            locked = probe
                            print(f"Detected round layout: {probe.lane.name}.", flush=True)
                        if now - last_hit >= interval and held_key is None and user32.GetForegroundWindow() == window:
                            key = KEY_A if ingot == HOT else KEY_D
                            if args.dry_run:
                                print("Hot ingot -> A" if ingot == HOT else "Cold ingot -> D", flush=True)
                            else:
                                logging.debug("%.3f %s -> %s", now, probe.lane.name, "A" if ingot == HOT else "D")
                                send_key(key, down=True)
                                held_key = key
                                release_at = now + 0.016
                            last_hit = now
                        break
                    if started - last_seen >= 0.45:
                        locked = None

                sleep(max(0.0, period - (perf_counter() - started)))
        finally:
            if held_key is not None:
                send_key(held_key, down=False)


def main() -> int:
    args = parse_args()
    if sys.platform != "win32":
        print("BlackSmith HIT Bot requires Windows.", file=sys.stderr)
        return 1
    try:
        run(args)
    except KeyboardInterrupt:
        return 0
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr, flush=True)
        if args.verbose:
            raise
        if getattr(sys, "frozen", False) and sys.stdin.isatty():
            input("Press Enter to close.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
