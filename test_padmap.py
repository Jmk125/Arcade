import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

import padmap
import padsetup


class FakeStick:
    """A cabinet encoder: 12 buttons in no particular order, the stick on two axes."""

    def __init__(self, iid=0):
        self.iid, self.buttons, self.axes = iid, [0] * 12, [0.0, 0.0]

    def get_guid(self): return "cab"
    def get_instance_id(self): return self.iid
    def get_numbuttons(self): return 12
    def get_numaxes(self): return 2
    def get_numhats(self): return 0
    def get_button(self, i): return self.buttons[i]
    def get_axis(self, i): return self.axes[i]
    def get_hat(self, i): raise pygame.error("no hat")


class PadTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.stick = FakeStick()
        for target, name, value in ((padmap, "CONFIG", Path(folder.name) / "controls.json"),
                                    (padmap, "_Raw", lambda i: self.stick),
                                    (pygame.joystick, "get_count", lambda: 1)):
            self.addCleanup(setattr, target, name, getattr(target, name))
            setattr(target, name, value)
        padmap._devices.clear()
        padmap._seats.clear()
        self.now = 0.0

    def event(self, kind, **k):
        return pygame.event.Event(kind, instance_id=0, joy=0, **k)

    def press(self, run, button=None, axis=None, value=0.0):
        self.now += 1
        if axis is None:
            self.stick.buttons[button] = 1
            run.event(self.event(pygame.JOYBUTTONDOWN, button=button), self.now)
            self.stick.buttons[button] = 0
        else:
            self.stick.axes[axis] = value
            run.event(self.event(pygame.JOYAXISMOTION, axis=axis, value=value), self.now)
            self.stick.axes[axis] = 0.0
        run.tick(self.now)

    def walk(self):
        run = padsetup.Setup({0: self.stick}, self.now, 0)
        for axis, value in ((1, -1.0), (1, 1.0), (0, -1.0), (0, 1.0)):
            self.press(run, axis=axis, value=value)
        self.now += 100
        run.tick(self.now)                    # no D-pad: one wait passes over all four
        self.assertEqual(padmap.TARGETS[run.step][0], "a")
        for button in (9, 4):                 # A and B are wired somewhere odd
            self.press(run, button)
        self.press(run, 9)                    # no X button: press a used one to skip it
        run.tick(self.now + 100)              # no Y button: wait and it skips itself
        self.now += 100
        self.press(run, 9)                    # no extra buttons either
        self.press(run, 9)
        self.press(run, 0)                    # left bumper
        self.press(run, 1)
        self.press(run, 2)                    # select
        self.press(run, 3)                    # start
        self.assertTrue(run.reviewing)
        return run

    def test_walk_through_saves_what_was_pressed(self):
        run = self.walk()
        self.press(run, 9)                    # the new A button saves
        self.assertEqual(run.done, "saved")
        saved = padmap.load()["cab#0"]
        self.assertEqual(saved["a"], ["b", 9])
        self.assertEqual(saved["up"], ["a", 1, -1])
        self.assertNotIn("x", saved)
        self.assertNotIn("y", saved)

    def test_other_button_on_last_screen_starts_over(self):
        run = self.walk()
        self.press(run, 11)
        self.assertEqual((run.step, run.mapping, run.done), (0, {}, None))

    def test_mapped_stick_looks_like_a_standard_pad(self):
        self.press(self.walk(), 9)
        pad = padmap.view(self.stick)
        self.stick.buttons[9] = 1
        self.stick.axes[0] = -1.0
        self.assertEqual([pad.get_button(i) for i in range(8)], [1, 0, 0, 0, 0, 0, 0, 0])
        self.assertEqual((pad.get_axis(0), pad.get_axis(1), pad.get_hat(0)), (-1.0, 0.0, (0, 0)))
        out = padmap.translate(self.event(pygame.JOYBUTTONDOWN, button=9))
        self.assertEqual([(e.type, e.button) for e in out], [(pygame.JOYBUTTONDOWN, 0)])
        out = padmap.translate(self.event(pygame.JOYBUTTONUP, button=9))
        self.assertEqual([(e.type, e.button) for e in out], [(pygame.JOYBUTTONUP, 0)])
        self.assertEqual(padmap.translate(self.event(pygame.JOYBUTTONDOWN, button=11)), [])

    def test_unmapped_controller_is_untouched(self):
        self.assertIs(padmap.view(self.stick), self.stick)
        ev = self.event(pygame.JOYBUTTONDOWN, button=11)
        self.assertEqual(padmap.translate(ev), [ev])

    def test_holding_a_button_picks_that_controller(self):
        other = FakeStick(1)
        pick = padsetup.Picker({0: self.stick, 1: other}, 0)
        other.buttons[5] = 1
        pick.tick(1)
        self.assertEqual(pick.last[1][0], "BUTTON 6")
        self.assertNotIn(0, pick.last)
        self.assertIsNone(pick.result)          # a tap only identifies
        pick.tick(3.5)
        self.assertEqual(pick.result, ("setup", 1))

    def two_pads(self):
        """An 8BitDo-like pad in the first port and the cabinet in the second."""
        bt, cab = FakeStick(0), FakeStick(1)
        bt.get_guid = lambda: "bt"
        padmap._Raw = lambda i: (bt, cab)[i]
        pygame.joystick.get_count = lambda: 2
        return bt, cab

    def test_set_up_controller_is_player_one_until_another_is_chosen(self):
        bt, cab = self.two_pads()
        self.assertEqual(padmap.seats(), [0, 1])
        padmap.save("cab#0", {"a": ["b", 3]})
        self.assertEqual(padmap.seats(), [1, 0])
        self.assertEqual(padmap.real_index(0), 1)
        padmap.set_player1("bt#0")
        self.assertEqual(padmap.seats(), [0, 1])
        padmap.save("cab#0", {"a": ["b", 4]})             # setting buttons up keeps the choice
        self.assertEqual(padmap.chosen(), "bt#0")
        padmap.clear()
        self.assertIsNone(padmap.chosen())

    def test_missing_player_one_falls_back(self):
        self.two_pads()
        padmap.save("cab#0", {"a": ["b", 3]})
        padmap.set_player1("gone#0")
        self.assertEqual(padmap.seats(), [1, 0])

    def test_extra_buttons(self):
        padmap.save("cab#0", {"extra1": ["b", 6], "extra2": ["b", 7]})
        pad = padmap.view(self.stick)
        self.stick.buttons[6] = self.stick.buttons[7] = 1
        self.assertEqual([i for i in range(pad.get_numbuttons()) if pad.get_button(i)], [8, 10])

    def test_dpad_is_separate_from_the_stick(self):
        self.stick.get_numhats = lambda: 1
        hat = [(0, 0)]
        self.stick.get_hat = lambda i: hat[0]
        run = padsetup.Setup({0: self.stick}, 0, 0)
        for axis, value in ((1, -1.0), (1, 1.0), (0, -1.0), (0, 1.0)):
            self.press(run, axis=axis, value=value)
        for value in ((0, 1), (0, -1), (-1, 0), (1, 0)):
            self.now += 1
            hat[0] = value
            run.event(self.event(pygame.JOYHATMOTION, hat=0, value=value), self.now)
            hat[0] = (0, 0)
            run.tick(self.now)
        self.assertEqual(padmap.TARGETS[run.step][0], "a")
        self.assertEqual(run.mapping["dup"], ["h", 0, 0, 1])
        run._save()
        pad = padmap.view(self.stick)
        hat[0] = (-1, 1)                       # a diagonal on the D-pad
        self.assertEqual((pad.get_hat(0), pad.get_axis(0), pad.get_axis(1)), ((-1, 1), 0.0, 0.0))
        out = padmap.translate(self.event(pygame.JOYHATMOTION, hat=0, value=(-1, 1)))
        self.assertEqual([(e.type, e.value) for e in out], [(pygame.JOYHATMOTION, (-1, 1))])
        hat[0] = (0, 0)
        out = padmap.translate(self.event(pygame.JOYHATMOTION, hat=0, value=(0, 0)))
        self.assertEqual([e.value for e in out], [(0, 0)])
        self.stick.axes[0] = 1.0               # the stick still moves only the axes
        self.assertEqual((pad.get_hat(0), pad.get_axis(0)), ((0, 0), 1.0))

    def test_going_back_over_a_skipped_dpad(self):
        run = padsetup.Setup({0: self.stick}, 0, 0)
        run.step = [t[0] for t in padmap.TARGETS].index("dup")
        run.skip(1)
        run.back(2)
        self.assertEqual(padmap.TARGETS[run.step][0], "dup")

    def test_holding_the_stick_goes_back(self):
        pick = padsetup.Picker({0: self.stick}, 0)
        pick.tick(0.5)
        self.stick.axes[0] = 1.0
        pick.tick(1)
        pick.tick(3.5)
        self.assertEqual(pick.result, ("back", None))

    def test_setup_ignores_the_other_controller(self):
        run = padsetup.Setup({0: self.stick, 1: FakeStick(1)}, 0, 1)
        run.event(self.event(pygame.JOYBUTTONDOWN, button=2), 1)
        self.assertEqual(run.mapping, {})

    def test_stick_is_read_even_without_an_event(self):
        run = padsetup.Setup({0: self.stick}, 0, 0)
        run.step = 3                            # asking for STICK RIGHT
        self.stick.axes[0] = 1.0
        run.tick(1)
        self.assertEqual(run.mapping["right"], ["a", 0, 1])
        self.assertEqual(run.message, "GOT IT: AXIS 1 +")

    def test_direction_sending_a_used_signal_says_so_and_waits(self):
        run = padsetup.Setup({0: self.stick}, 0, 0)
        run.step, run.mapping = 3, {"left": ["a", 0, -1]}
        self.stick.axes[0] = -1.0
        run.tick(1)
        self.assertEqual(run.step, 3)
        self.assertIn("STICK LEFT", run.message)

    def test_bad_starting_reading_does_not_block_a_direction(self):
        self.stick.axes[1] = 1.0                # reads as "down" when the walk-through starts
        run = padsetup.Setup({0: self.stick}, 0, 0)
        self.stick.axes[1] = 0.0
        run.step = 1                            # asking for STICK DOWN
        self.press(run, axis=1, value=1.0)
        self.assertEqual(run.mapping["down"], ["a", 1, 1])

    def test_walking_away_cancels(self):
        run = padsetup.Setup({0: self.stick}, 0, 0)
        run.tick(100)
        self.assertEqual(run.done, "cancelled")
        self.assertEqual(padmap.load(), {})


if __name__ == "__main__":
    unittest.main()
