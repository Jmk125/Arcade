"""
Arcade controller mapping.

A home-built cabinet reports its buttons in whatever order they happen to be wired. The launcher's
CONTROLLER setup records which wire is which (controls.json), and this module makes a mapped controller
look like an ordinary gamepad:

    buttons 0=A 1=B 2=X 3=Y 4=LB 5=RB 6=SELECT 7=START 8=EXTRA 1 10=EXTRA 2, stick on axes 0 and 1,
    D-pad (if there is one) on hat 0

It also records which controller is player 1. Games number players in the order pygame lists controllers, so
the patch below puts player 1's controller first. Unless one has been chosen, that is the set-up (arcade) one.

The launcher translates its own events with translate(). Games are started through this file
(python padmap.py <game.py>), which patches pygame before the game runs, so no game needs changing.
Controllers that were never set up are left exactly as they are.
"""
import json
import os
import sys
from pathlib import Path

import pygame

CONFIG = Path(os.environ.get("ARCADE_CONTROLS", Path(__file__).resolve().parent / "controls.json"))

# (name, what the setup screen asks for, a hint about what it does)
TARGETS = [
    ("up", "STICK UP", "move up"),
    ("down", "STICK DOWN", "move down"),
    ("left", "STICK LEFT", "move left"),
    ("right", "STICK RIGHT", "move right"),
    ("dup", "D-PAD UP", "no D-pad? push the stick to skip all four"),
    ("ddown", "D-PAD DOWN", "down on the D-pad"),
    ("dleft", "D-PAD LEFT", "left on the D-pad"),
    ("dright", "D-PAD RIGHT", "right on the D-pad"),
    ("a", "BUTTON A", "the main button: OK, jump, fire"),
    ("b", "BUTTON B", "the second button: back, cancel"),
    ("x", "BUTTON X", "third action button"),
    ("y", "BUTTON Y", "fourth action button"),
    ("extra1", "EXTRA BUTTON 1", "a fifth button on the panel"),
    ("extra2", "EXTRA BUTTON 2", "a sixth button on the panel"),
    ("lb", "LEFT BUMPER", "extra button on the left, pinball flipper"),
    ("rb", "RIGHT BUMPER", "extra button on the right, pinball flipper"),
    ("select", "SELECT / COIN", "menu, back"),
    ("start", "START", "start and pause"),
]
# position = virtual button number.  9 is left empty: some games read it as Start.
BUTTONS = ["a", "b", "x", "y", "lb", "rb", "select", "start", "extra1", None, "extra2"]
THRESHOLD = 0.6

_Raw = pygame.joystick.Joystick      # the real class, kept from before any patching
_devices = {}                        # instance id -> Device, only for controllers that have a mapping
_seats = {}                          # controller count -> real pygame index for each player position


def _read():
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def load():
    data = _read().get("devices")
    return data if isinstance(data, dict) else {}


def chosen():
    """The controller picked as player 1, or None if nobody has picked."""
    return _read().get("player1")


def _write(devices, player1):
    data = {"devices": devices}
    if player1:
        data["player1"] = player1
    tmp = CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
    os.replace(tmp, CONFIG)
    _devices.clear()
    _seats.clear()


def save(key, mapping):
    devices = load()
    devices[key] = mapping
    _write(devices, chosen())


def set_player1(key):
    _write(load(), key)


def clear():
    _write({}, None)


def _mapping(devices, key):
    return devices.get(key) or devices.get(key.rsplit("#", 1)[0] + "#0")


def first(joys):
    """Which of these controllers is player 1: the chosen one, else the first that was set up, else the first."""
    if not joys:
        return 0
    keys = [device_key(j) for j in joys]
    want = chosen()
    if want in keys:
        return keys.index(want)
    devices = load()
    return next((n for n, key in enumerate(keys) if _mapping(devices, key)), 0)


def seats():
    """Real pygame controller numbers, in player order."""
    count = pygame.joystick.get_count()
    if count not in _seats:
        order = list(range(count))
        if count > 1:
            try:
                order.insert(0, order.pop(first([_Raw(i) for i in range(count)])))
            except pygame.error:
                pass
        _seats[count] = order
    return _seats[count]


def real_index(index):
    order = seats()
    return order[index] if 0 <= index < len(order) else index


def device_key(joy):
    """Identifies a controller. Twin USB boards share an id, so they are also numbered in plug-in order."""
    guid, mine, n = joy.get_guid(), joy.get_instance_id(), 0
    for i in range(pygame.joystick.get_count()):
        other = _Raw(i)
        if other.get_instance_id() == mine:
            break
        n += other.get_guid() == guid
    return "%s#%d" % (guid, n)


def held(source, buttons, axes, hats):
    """Is this physical input pressed?  source: ["b", n] | ["a", axis, sign] | ["h", hat, x, y]"""
    kind, n = source[0], source[1]
    if kind == "b":
        return bool(buttons(n))
    if kind == "a":
        return axes(n) * source[2] > THRESHOLD
    x, y = hats(n)
    return (source[2] != 0 and x == source[2]) or (source[3] != 0 and y == source[3])


def raw_held(joy, source):
    try:
        return held(source, joy.get_button, joy.get_axis, joy.get_hat)
    except pygame.error:
        return False


class Device:
    """A mapped controller.  Answers like a pygame joystick, in standard gamepad numbering."""

    def __init__(self, joy, mapping):
        self.joy, self.mapping = joy, mapping
        self.reset()

    def reset(self):
        self.raw_b, self.raw_a, self.raw_h = {}, {}, {}      # physical state, as told by events
        self.sent_b = [False] * len(BUTTONS)
        self.sent_a = [0.0, 0.0]
        self.sent_h = (0, 0)

    def __getattr__(self, name):
        return getattr(self.joy, name)

    def _down(self, target):
        source = self.mapping.get(target)
        return bool(source) and raw_held(self.joy, source)

    def get_numbuttons(self):
        return len(BUTTONS)

    def get_numaxes(self):
        return 2

    def get_numhats(self):
        return 1

    def get_numballs(self):
        return 0

    def get_button(self, i):
        return int(self._down(BUTTONS[i])) if 0 <= i < len(BUTTONS) else 0

    def get_axis(self, i):
        if i not in (0, 1):
            return 0.0
        low, high = ("left", "right") if i == 0 else ("up", "down")
        return float(self._down(high)) - float(self._down(low))

    def get_hat(self, i):
        # The D-pad only.  The stick is reported on the axes, so one push is never counted twice.
        return self._dpad(self._down) if i == 0 else (0, 0)

    @staticmethod
    def _dpad(down):
        return (int(down("dright")) - int(down("dleft")), int(down("dup")) - int(down("ddown")))

    def events(self, ev):
        """Turn one physical event into the standard-gamepad events it amounts to."""
        if ev.type in (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP):
            self.raw_b[ev.button] = ev.type == pygame.JOYBUTTONDOWN
        elif ev.type == pygame.JOYAXISMOTION:
            self.raw_a[ev.axis] = ev.value
        elif ev.type == pygame.JOYHATMOTION:
            self.raw_h[ev.hat] = ev.value

        def down(target):
            source = self.mapping.get(target)
            return bool(source) and held(source, lambda n: self.raw_b.get(n, False),
                                         lambda n: self.raw_a.get(n, 0.0), lambda n: self.raw_h.get(n, (0, 0)))

        who = dict(instance_id=ev.instance_id, joy=getattr(ev, "joy", ev.instance_id))
        out = []
        for i, name in enumerate(BUTTONS):
            now = down(name)
            if now != self.sent_b[i]:
                self.sent_b[i] = now
                out.append(pygame.event.Event(pygame.JOYBUTTONDOWN if now else pygame.JOYBUTTONUP, button=i, **who))
        for axis, (low, high) in enumerate((("left", "right"), ("up", "down"))):
            value = float(down(high)) - float(down(low))
            if value != self.sent_a[axis]:
                self.sent_a[axis] = value
                out.append(pygame.event.Event(pygame.JOYAXISMOTION, axis=axis, value=value, **who))
        pad = self._dpad(down)
        if pad != self.sent_h:
            self.sent_h = pad
            out.append(pygame.event.Event(pygame.JOYHATMOTION, hat=0, value=pad, **who))
        return out


def view(joy):
    """The controller as games should see it: translated if it has been set up, otherwise itself."""
    devices = load()
    if not devices:
        return joy
    key = device_key(joy)
    mapping = _mapping(devices, key)
    if not mapping:
        return joy
    iid = joy.get_instance_id()
    dev = _devices.get(iid)
    if dev is None or dev.mapping != mapping:
        dev = _devices[iid] = Device(joy, mapping)
    dev.joy = joy
    return dev


RAW_EVENTS = (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP, pygame.JOYAXISMOTION, pygame.JOYHATMOTION)


def translate(ev):
    """List of events to act on in place of ev."""
    if ev.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
        _seats.clear()                        # who is plugged in has changed
    if ev.type in RAW_EVENTS:
        dev = _devices.get(getattr(ev, "instance_id", None))
        if dev:
            return dev.events(ev)
    return [ev]


def reset_state():
    for dev in _devices.values():
        dev.reset()


def install():
    """Patch pygame so a game sees mapped controllers as standard gamepads."""
    get, poll, wait = pygame.event.get, pygame.event.poll, pygame.event.wait
    queue = []

    def seated(ev):
        """A newly added controller is announced under the number the game will find it at."""
        out = translate(ev)
        if ev.type == pygame.JOYDEVICEADDED and ev.device_index in seats():
            data = dict(ev.dict, device_index=seats().index(ev.device_index))
            out = [pygame.event.Event(ev.type, data)]
        return out

    def new_get(*a, **k):
        out = queue[:]
        queue.clear()
        for ev in get(*a, **k):
            out.extend(seated(ev))
        return out

    def single(fetch):
        def f(*a, **k):
            if not queue:
                queue.extend(seated(fetch(*a, **k)))
            return queue.pop(0) if queue else pygame.event.Event(pygame.NOEVENT)
        return f

    pygame.event.get, pygame.event.poll, pygame.event.wait = new_get, single(poll), single(wait)
    pygame.joystick.Joystick = lambda index: view(_Raw(real_index(index)))

    try:                                   # SDL's own gamepad layer would bypass the mapping: hide mapped pads from it
        from pygame._sdl2 import controller
    except ImportError:
        return
    is_controller, make_controller = controller.is_controller, controller.Controller

    def new_is_controller(index):
        index = real_index(index)
        if isinstance(view(_Raw(index)), Device):
            return False
        return is_controller(index)
    controller.is_controller = new_is_controller
    controller.Controller = lambda index: make_controller(real_index(index))


def run_game(entry):
    import runpy
    entry = os.path.abspath(entry)
    sys.argv = [entry] + sys.argv[2:]
    sys.path[0] = os.path.dirname(entry)
    try:
        install()
    except Exception as ex:                 # a game with unmapped buttons beats a game that will not start
        print("controller mapping not applied:", ex, file=sys.stderr)
    runpy.run_path(entry, run_name="__main__")


if __name__ == "__main__":
    run_game(sys.argv[1])
