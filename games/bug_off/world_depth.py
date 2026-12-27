"""Queue raised scenery by its screen-space ground contact for one camera."""
from contextlib import contextmanager
from functools import partial


@contextmanager
def collect(renderer, camera_y):
    previous = getattr(renderer, "_scenery", None)
    entries = []
    renderer._scenery = (camera_y, entries)
    try:
        yield entries
    finally:
        renderer._scenery = previous


def place(renderer, base_y, draw, *args):
    # Standalone art previews and menus have no world entity pass.
    queue = getattr(renderer, "_scenery", None)
    if queue is None:
        draw(*args)
    else:
        camera_y, entries = queue
        entries.append((camera_y + base_y, 2, partial(draw, *args)))
