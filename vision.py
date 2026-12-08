from dataclasses import dataclass
from typing import NamedTuple

import numpy as np


class Rect(NamedTuple):
    left: int
    top: int
    right: int
    bottom: int

    def translated(self, x: int, y: int) -> "Rect":
        return Rect(self.left + x, self.top + y, self.right + x, self.bottom + y)


@dataclass(frozen=True)
class Lane:
    name: str
    center_x: float
    top: float
    width: float
    height: float


LANES = (
    Lane("Single player", 0.5, 0, 1, 1),
    Lane("Top half", 0.5, 0, 1, 0.5),
    Lane("Top-left quadrant", 0.25, 0, 0.5, 0.5),
)

HOT = 0
COLD = 1

# Color tolerances for the two shades of the ingot face and the dark bottom
# edge. Matching both rows rejects similarly colored shapes in menus/overlays.
FACE = ((0, 15, 216), (57, 43, 33))  # BGR
EDGE = ((8, 0, 101), (22, 11, 13))


@dataclass
class LaneProbe:
    lane: Lane
    bounds: Rect
    columns: np.ndarray
    rows: np.ndarray

    @classmethod
    def for_client(cls, lane: Lane, width: int, height: int) -> "LaneProbe | None":
        # Unity fits a 16:9 playfield inside each viewport. The background
        # extends beyond it on narrower or wider displays.
        scale = min(lane.height * height / 1440, lane.width * width / 2560)
        origin_x = lane.center_x * width
        origin_y = (lane.top + lane.height / 2) * height - 720 * scale
        # The first ingot is 370 units wide at a viewport height of 1440.
        # The first group sits just before the leading edge. The other groups
        # sample the left side of each ingot, clear of markings and reflections.
        columns = np.rint(origin_x + scale * np.array([
            [-594, -582, -570], [-525, -500, -475], [-155, -130, -105], [215, 240, 265],
        ])).astype(np.intp)
        rows = np.rint(origin_y + scale * np.array([827, 833, 929])).astype(np.intp)
        if columns[0, 0] < 0 or columns[2, -1] >= width or rows[-1] >= height:
            return None
        columns = columns[np.all(columns < width, axis=1)]
        bounds = Rect(int(columns[0, 0]), int(rows[0]), int(columns[-1, -1]) + 1, int(rows[-1]) + 1)
        return cls(lane, bounds, columns, rows)

    def read(self, frame: np.ndarray, region: Rect) -> int | None:
        columns = self.columns - region.left
        rows = self.rows - region.top
        colors = frame[rows[:, None, None], columns[None, :, :], :3].astype(np.int16)
        faces = colors[:2]
        edges = colors[2]
        face_votes = np.max(np.abs(faces[..., None, :] - _FACE), axis=-1) <= 8
        edge_votes = np.max(np.abs(edges[..., None, :] - _EDGE), axis=-1) <= 12
        matches = (np.count_nonzero(face_votes, axis=(0, 2)) >= 4) & (edge_votes.sum(axis=1) >= 2)
        first = np.flatnonzero(matches[1])
        if len(first) == 1 and np.any(matches[2:]) and not np.any(matches[0]):
            return int(first[0])
        return None


_FACE = np.asarray(FACE, dtype=np.int16)
_EDGE = np.asarray(EDGE, dtype=np.int16)


def enclosing_bounds(probes: list[LaneProbe]) -> Rect:
    return Rect(
        min(probe.bounds.left for probe in probes),
        min(probe.bounds.top for probe in probes),
        max(probe.bounds.right for probe in probes),
        max(probe.bounds.bottom for probe in probes),
    )
