import unittest

import numpy as np

from vision import COLD, EDGE, FACE, HOT, LANES, LaneProbe, Rect, enclosing_bounds


def conveyor(width, height, first, second, *, center=0.5, panel_width=1.0, panel_height=1.0):
    frame = np.full((height, width, 4), 144, dtype=np.uint8)
    scale = min(height * panel_height / 1440, width * panel_width / 2560)
    left = round(width * center - 560 * scale)
    middle = round(width * center - 190 * scale)
    right = round(width * center + 180 * scale)
    pad = height * panel_height / 2 - 720 * scale
    top, edge, bottom = (round(pad + y * scale) for y in (818, 925, 945))
    for start, end, metal in ((left, middle, first), (middle, right, second)):
        frame[top:edge, start:end, :3] = FACE[metal]
        frame[edge:bottom, start:end, :3] = EDGE[metal]
    return frame


class DetectorTests(unittest.TestCase):
    def test_layouts_at_different_sizes_and_aspect_ratios(self):
        for width, height in ((640, 480), (1024, 768), (1920, 1080), (3440, 1440), (3840, 2160)):
            for lane in LANES:
                for first in (HOT, COLD):
                    with self.subTest(size=(width, height), lane=lane.name, first=first):
                        probes = [LaneProbe.for_client(candidate, width, height) for candidate in LANES]
                        bounds = enclosing_bounds(probes)
                        frame = conveyor(width, height, first, COLD, center=lane.center_x,
                                         panel_width=lane.width, panel_height=lane.height)
                        cropped = frame[bounds.top:bounds.bottom, bounds.left:bounds.right]
                        results = [probe.read(cropped, bounds) for probe in probes]
                        self.assertEqual(results, [first if probe.lane == lane else None for probe in probes])

    def test_rejects_single_menu_ingot_and_darker_pause_overlay(self):
        width, height = 1280, 720
        bounds = Rect(0, 0, width, height)
        probe = LaneProbe.for_client(LANES[0], width, height)
        frame = conveyor(width, height, HOT, HOT)
        self.assertIsNone(probe.read(frame // 2, bounds))
        frame[:, width // 2 - 95:] = 144
        self.assertIsNone(probe.read(frame, bounds))


if __name__ == "__main__":
    unittest.main()
