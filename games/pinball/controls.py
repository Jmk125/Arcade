"""Remappable input. Bindings are strings so they save to JSON:
   "k:<keyname>"      keyboard key   (pygame.key.name)
   "b:<n>"            joystick button
   "h:<dir>"          joystick hat   (left/right/up/down)
   "a:<n>:<+|->"      joystick axis direction (sticks and analog triggers)
"""
import pygame

ACTIONS = [
    ("left", "LEFT FLIPPER"),
    ("right", "RIGHT FLIPPER"),
    ("launch", "LAUNCH / PLUNGER"),
    ("nudge_l", "NUDGE LEFT"),
    ("nudge_r", "NUDGE RIGHT"),
    ("nudge_u", "NUDGE UP"),
    ("pause", "PAUSE / MENU"),
]
SLOTS = 3

DEFAULTS = {
    "left": ["k:left shift", "k:left", "b:4"],
    "right": ["k:right shift", "k:right", "b:5"],
    "launch": ["k:space", "k:down", "b:0"],
    "nudge_l": ["k:z", "b:2", ""],
    "nudge_r": ["k:/", "b:1", ""],
    "nudge_u": ["k:up", "b:3", ""],
    "pause": ["k:escape", "k:return", "b:7"],
}

HAT = {"left": (-1, 0), "right": (1, 0), "up": (0, 1), "down": (0, -1)}


def default_bindings():
    return {k: list(v) for k, v in DEFAULTS.items()}


def clean_bindings(data):
    out = default_bindings()
    if isinstance(data, dict):
        for k in out:
            v = data.get(k)
            if isinstance(v, list):
                v = [x if isinstance(x, str) else "" for x in v][:SLOTS]
                out[k] = v + [""] * (SLOTS - len(v))
    return out


def pretty(b):
    if not b:
        return "-"
    kind, _, rest = b.partition(":")
    if kind == "k":
        return rest.upper()
    if kind == "b":
        return "BTN " + rest
    if kind == "h":
        return "HAT " + rest.upper()
    if kind == "a":
        n, _, sign = rest.partition(":")
        return f"AXIS {n}{sign}"
    return b


def event_to_binding(ev, axis_rest=None):
    """Turn a pygame event into a binding string, or None if it isn't a bindable press."""
    if ev.type == pygame.KEYDOWN:
        return "k:" + pygame.key.name(ev.key)
    if ev.type == pygame.JOYBUTTONDOWN:
        return f"b:{ev.button}"
    if ev.type == pygame.JOYHATMOTION and ev.value != (0, 0):
        for name, v in HAT.items():
            if ev.value == v:
                return "h:" + name
    if ev.type == pygame.JOYAXISMOTION:
        rest = (axis_rest or {}).get(ev.axis, 0.0)
        if abs(ev.value - rest) > 0.6:
            return f"a:{ev.axis}:{'+' if ev.value > rest else '-'}"
    return None


class Input:
    """Polls keyboard and every connected joystick; reports which actions are held."""

    def __init__(self, bindings):
        self.bindings = clean_bindings(bindings)
        self.joys = []
        self.rest = {}
        self.held = {a: False for a, _ in ACTIONS}
        self.prev = dict(self.held)
        self.scan()

    def scan(self):
        self.joys = []
        try:
            for i in range(pygame.joystick.get_count()):
                j = pygame.joystick.Joystick(i)
                try:
                    j.init()
                except Exception:
                    pass
                self.joys.append(j)
        except Exception:
            pass
        self.rest = {}
        for ji, j in enumerate(self.joys):
            try:
                for a in range(j.get_numaxes()):
                    v = j.get_axis(a)
                    # triggers rest at -1 on many pads; remember the resting value per axis
                    self.rest[(ji, a)] = v if abs(v) > 0.9 else 0.0
            except Exception:
                pass

    def rest_for_events(self):
        return {a: v for (ji, a), v in self.rest.items()}

    def _down(self, b, keys):
        if not b:
            return False
        kind, _, rest = b.partition(":")
        try:
            if kind == "k":
                code = pygame.key.key_code(rest)
                return bool(keys[code])
            for ji, j in enumerate(self.joys):
                if kind == "b":
                    if int(rest) < j.get_numbuttons() and j.get_button(int(rest)):
                        return True
                elif kind == "h":
                    for h in range(j.get_numhats()):
                        v = j.get_hat(h)
                        hv = HAT.get(rest)
                        if hv and ((hv[0] and v[0] == hv[0]) or (hv[1] and v[1] == hv[1])):
                            return True
                elif kind == "a":
                    n, _, sign = rest.partition(":")
                    n = int(n)
                    if n < j.get_numaxes():
                        v = j.get_axis(n)
                        r = self.rest.get((ji, n), 0.0)
                        d = v - r
                        if (sign == "+" and d > 0.55) or (sign == "-" and d < -0.55):
                            return True
        except Exception:
            return False
        return False

    def poll(self):
        """Returns (held, pressed) dicts for the bindable game actions."""
        keys = pygame.key.get_pressed()
        self.prev = dict(self.held)
        for a, _ in ACTIONS:
            self.held[a] = any(self._down(b, keys) for b in self.bindings[a])
        pressed = {a: self.held[a] and not self.prev[a] for a in self.held}
        released = {a: self.prev[a] and not self.held[a] for a in self.held}
        return self.held, pressed, released
