"""The CONTROLLER screens: pick which controller to set up, then answer for each direction and button in turn.
Both work on the raw controller, so it does not matter how the cabinet is wired or what was mapped before."""
import pygame

import padmap

SKIP_AFTER = 15.0        # seconds with nothing pressed before a question is skipped
REVIEW_FOR = 60.0        # the last screen cancels itself after this long
HOLD = 2.0               # holding a button this long picks a controller; holding the stick goes back
PICK_FOR = 40.0          # the picking screen closes itself after this long with nothing pressed
STICK = ("up", "down", "left", "right")
DPAD = ("dup", "ddown", "dleft", "dright")


def order(joys):
    """Controller numbers as shown on screen: in the order they were connected."""
    return sorted(joys)


def active(joy, rest, iid):
    """The first input being held on a controller, or None.  rest remembers where each axis idles."""
    try:
        for b in range(joy.get_numbuttons()):
            if joy.get_button(b):
                return ["b", b]
        for a in range(joy.get_numaxes()):
            value = joy.get_axis(a)
            # axes 1 and 2 are the stick, which always rests in the middle: a bad first reading must not
            # block a direction.  Only the others (triggers) can idle at one end.
            idle = 0.0 if a < 2 else rest.setdefault((iid, a), value)
            if abs(value) > 0.7 and abs(value - idle) > 0.7:
                return ["a", a, 1 if value > 0 else -1]
        for h in range(joy.get_numhats()):
            x, y = joy.get_hat(h)
            if (x == 0) != (y == 0):
                return ["h", h, x, y]
    except pygame.error:
        pass
    return None


def describe(source):
    """An input in words, so odd wiring can be seen on screen."""
    if source[0] == "b":
        return "BUTTON %d" % (source[1] + 1)
    if source[0] == "a":
        return "AXIS %d %s" % (source[1] + 1, "+" if source[2] > 0 else "-")
    x, y = source[2], source[3]
    return "HAT " + ("LEFT" if x < 0 else "RIGHT" if x > 0 else "UP" if y > 0 else "DOWN")


class Picker:
    """Shows which controller is which: whatever is pressed lights up on that controller's line."""

    def __init__(self, joys, now, purpose="setup"):
        self.joys = joys
        self.purpose = purpose                # "setup" its buttons, or choose who is "player1"
        self.result = None                    # ("setup", instance id) | ("back", None)
        self.deadline = now + PICK_FOR
        self.last = {}                        # instance id -> (what was last pressed, when)
        self.since = {}                       # instance id -> (kind, when the hold started)
        self.rest = {}
        self.ignore = {i for i, j in joys.items() if self._pressed(i, j)}    # must let go first

    def _pressed(self, iid, joy):
        """(kind, label) for what is held on this controller right now, or None."""
        source = active(joy, self.rest, iid)
        if source is None:
            return None
        return "button" if source[0] == "b" else "stick", describe(source)

    def progress(self, iid, now):
        """How far a held button has got towards picking this controller, 0..1."""
        kind, start = self.since.get(iid, (None, now))
        return min(1.0, (now - start) / HOLD) if kind == "button" else 0.0

    def event(self, ev, now):
        if ev.type != pygame.KEYDOWN:
            return
        ids, n = order(self.joys), ev.key - pygame.K_1
        if ev.key == pygame.K_ESCAPE:
            self.result = ("back", None)
        elif 0 <= n < min(9, len(ids)):
            self.result = ("setup", ids[n])

    def tick(self, now):
        for iid, joy in list(self.joys.items()):
            pressed = self._pressed(iid, joy)
            if pressed is None:
                self.ignore.discard(iid)
                self.since.pop(iid, None)
                continue
            if iid in self.ignore:
                continue
            kind, label = pressed
            self.last[iid] = (label, now)
            self.deadline = now + PICK_FOR
            if self.since.get(iid, (None,))[0] != kind:
                self.since[iid] = (kind, now)
            elif now - self.since[iid][1] >= HOLD and not self.result:
                self.result = ("setup", iid) if kind == "button" else ("back", None)
        if not self.result and (now >= self.deadline or not self.joys):
            self.result = ("back", None)


class Setup:
    def __init__(self, joys, now, iid):
        self.joys = joys                      # instance id -> raw joystick (the launcher's live dictionary)
        self.iid = iid                        # the controller being set up; the others are ignored
        self.restart(now)

    def restart(self, now):
        self.touched = False                  # has anything been pressed on it yet?
        self.step = 0
        self.mapping = {}
        self.deadline = now + SKIP_AFTER
        self.wait_for = []                    # physical inputs that must be let go before the next question
        self.done = None                      # "saved" | "cancelled"
        self.message = ""
        # where each axis rests, so a trigger that idles at one end is not read as pressed
        self.rest = {(i, a): j.get_axis(a) for i, j in self.joys.items() for a in range(j.get_numaxes())}
        for i, j in self.joys.items():        # let go of whatever chose this menu item
            self.wait_for += [(i, ["b", b]) for b in range(j.get_numbuttons()) if j.get_button(b)]

    @property
    def reviewing(self):
        return self.step >= len(padmap.TARGETS)

    def _source(self, ev):
        if ev.type == pygame.JOYBUTTONDOWN:
            return ["b", ev.button]
        if ev.type == pygame.JOYHATMOTION:
            x, y = ev.value
            return ["h", ev.hat, x, y] if (x == 0) != (y == 0) else None
        if ev.type == pygame.JOYAXISMOTION and abs(ev.value) > 0.7:
            idle = 0.0 if ev.axis < 2 else self.rest.get((ev.instance_id, ev.axis), 0.0)
            if abs(ev.value - idle) > 0.7:
                return ["a", ev.axis, 1 if ev.value > 0 else -1]
        return None

    def _next(self, now, step=1):
        self.step += step
        self.deadline = now + (REVIEW_FOR if self.reviewing else SKIP_AFTER)

    def back(self, now):
        if self.step:
            self._next(now, -1)
            name = padmap.TARGETS[self.step][0]
            if name in DPAD and "dup" not in self.mapping:     # the D-pad was passed over as a whole
                self.step = [t[0] for t in padmap.TARGETS].index("dup")
                name = "dup"
            self.mapping.pop(name, None)
            self.message = ""

    def skip(self, now):
        if not self.reviewing:
            name, ask, _ = padmap.TARGETS[self.step]
            if name == "dup":                                  # no UP means no D-pad at all
                self.message = "SKIPPED THE D-PAD"
                self._next(now, len(DPAD))
            else:
                self.message = "SKIPPED " + ask
                self._next(now)

    def _save(self):
        joy = self.joys.get(self.iid)
        if joy is None or not self.mapping:
            self.done = "cancelled"
            return
        padmap.save(padmap.device_key(joy), self.mapping)
        self.done = "saved"

    def event(self, ev, now):
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                self.done = "cancelled"
            elif ev.key == pygame.K_BACKSPACE:
                self.back(now)
            elif ev.key in (pygame.K_s, pygame.K_RIGHT):
                self.skip(now)
            elif ev.key == pygame.K_RETURN and self.reviewing:
                self._save()
            return
        if ev.type not in (pygame.JOYBUTTONDOWN, pygame.JOYHATMOTION, pygame.JOYAXISMOTION):
            return
        source = self._source(ev)
        if source is not None and ev.instance_id == self.iid:
            self._take(source, now)

    def _take(self, source, now):
        if self.wait_for or self.done:
            return
        if self.reviewing:
            keep = [self.mapping[t] for t in ("a", "start") if t in self.mapping]
            self.wait_for = [(self.iid, source)]
            if not keep or source in keep:
                self._save()
            else:
                self.restart(now)
                self.wait_for = [(self.iid, source)]
            return
        self.touched = True
        self.wait_for = [(self.iid, source)]
        used = next((t for t, s in self.mapping.items() if s == source), None)
        if used:
            names = {name: ask for name, ask, _ in padmap.TARGETS}
            if padmap.TARGETS[self.step][0] in STICK + DPAD[1:]:   # a direction is never skipped by accident
                self.message = "THAT SENDS THE SAME AS %s (%s)" % (names[used], describe(source))
            else:                                  # pressing something already used means "I don't have that one"
                self.skip(now)
            return
        self.mapping[padmap.TARGETS[self.step][0]] = source
        self.message = "GOT IT: " + describe(source)
        self._next(now)

    def tick(self, now):
        if self.iid not in self.joys:               # unplugged
            self.done = "cancelled"
            return
        if self.wait_for:
            self.wait_for = [(i, s) for i, s in self.wait_for if i in self.joys and padmap.raw_held(self.joys[i], s)]
            if self.wait_for:
                self.deadline = max(self.deadline, now + 5)
        elif not self.done:
            # also read the controller directly, the same way the picking screen does, in case no event arrived
            source = active(self.joys[self.iid], {(self.iid, a): v for (i, a), v in self.rest.items() if i == self.iid}, self.iid)
            if source is not None:
                self._take(source, now)
        if self.done or now < self.deadline:
            return
        if self.reviewing or not self.touched:      # nobody is there
            self.done = "cancelled"
        else:
            self.skip(now)
