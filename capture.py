import logging

import numpy as np
from mss import MSS

from vision import Rect


def dxgi_output(region: Rect):
    # DXcam 0.3.0 lists resolutions publicly but omits desktop offsets.
    # Use its output descriptors to distinguish identical monitors and map crops.
    from dxcam import __factory as factory

    for device, outputs in enumerate(factory.outputs):
        for index, output in enumerate(outputs):
            output.update_desc()
            if not output.attached_to_desktop:
                continue
            desktop = output.desc.DesktopCoordinates
            if (desktop.left <= region.left < region.right <= desktop.right
                    and desktop.top <= region.top < region.bottom <= desktop.bottom):
                return device, index, desktop.left, desktop.top
    return None


class Capture:
    def __init__(self, backend: str):
        self.backend = backend
        self.camera = None
        self.output = None
        self.gdi = None

    def __enter__(self) -> "Capture":
        return self

    def __exit__(self, *_exc) -> None:
        try:
            self.close_camera()
        finally:
            if self.gdi is not None:
                self.gdi.close()

    def close_camera(self) -> None:
        if self.camera is not None:
            self.camera.release()
            self.camera = None

    def configure(self, region: Rect) -> None:
        if self.backend == "gdi":
            return

        try:
            output = dxgi_output(region)
            if output == self.output:
                return
            self.close_camera()
            self.output = output
            if output is not None:
                from dxcam import create

                device, index, _, _ = output
                self.camera = create(device_idx=device, output_idx=index, output_color="BGRA",
                                     processor_backend="numpy")
        except Exception as error:
            logging.debug("DXGI initialization failed", exc_info=True)
            print(f"DXGI unavailable ({error}). Using desktop capture.", flush=True)

    def grab(self, region: Rect) -> np.ndarray | None:
        if self.camera is not None:
            _, _, left, top = self.output
            try:
                return self.camera.grab_view(region.translated(-left, -top))
            except Exception as error:
                logging.debug("DXGI capture interrupted", exc_info=True)
                self.close_camera()
                self.output = None
                print(f"DXGI interrupted ({error}). Trying desktop capture.", flush=True)
        if self.gdi is None:
            self.gdi = MSS()
        return np.asarray(self.gdi.grab(tuple(region)))

    @property
    def name(self) -> str:
        return "DXGI" if self.camera is not None else "GDI"
