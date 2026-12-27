"""The CONTROLLER setup walk-through: asks for each direction and button in turn and records what was pressed.
Works on the raw controller, so it does not matter how the cabinet is wired or what was mapped before."""
import pygame

import padmap

SKIP_AFTER = 15.0        # seconds with nothing pressed before a question is skipped
REVIEW_FOR = 60.0        # the last screen cancels itself after this long


class Setup:
    def __init__(self, joys, now):
        self.joys = joys                      # instance id -> raw joystick (the launcher's live dictionary)
        self.restart(now)

    def restart(self, now):
        self.iid = None                       # the controller being set up: whichever is pressed first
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
            if abs(ev.value - self.rest.get((ev.instance_id, ev.axis), 0.0)) > 0.7:
                return ["a", ev.axis, 1 if ev.value > 0 else -1]
        return None

    def _next(self, now, step=1):
        self.step += step
        self.deadline = now + (REVIEW_FOR if self.reviewing else SKIP_AFTER)

    def back(self, now):
        if self.step:
            self._next(now, -1)
            self.mapping.pop(padmap.TARGETS[self.step][0], None)
            self.message = ""

    def skip(self, now):
        if not self.reviewing:
            self.message = "SKIPPED " + padmap.TARGETS[self.step][1]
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
        if source is None or self.wait_for or (self.iid is not None and ev.instance_id != self.iid):
            return
        if self.reviewing:
            keep = [self.mapping[t] for t in ("a", "start") if t in self.mapping]
            self.wait_for = [(ev.instance_id, source)]
            if not keep or source in keep:
                self._save()
            else:
                self.restart(now)
                self.wait_for = [(ev.instance_id, source)]
            return
        self.iid = ev.instance_id
        self.wait_for = [(ev.instance_id, source)]
        if source in self.mapping.values():       # pressing something already used means "I don't have that one"
            self.skip(now)
            return
        self.mapping[padmap.TARGETS[self.step][0]] = source
        self.message = "GOT IT"
        self._next(now)

    def tick(self, now):
        if self.wait_for:
            self.wait_for = [(i, s) for i, s in self.wait_for if i in self.joys and padmap.raw_held(self.joys[i], s)]
            if self.wait_for:
                self.deadline = max(self.deadline, now + 5)
        if self.done or now < self.deadline:
            return
        if self.reviewing or self.iid is None:      # nobody is there
            self.done = "cancelled"
        else:
            self.skip(now)
