import unittest
from unittest.mock import Mock, patch

import main
import troopers


class RosterTests(unittest.TestCase):
    def start(self, humans, cpu=False):
        self.app = main.App.__new__(main.App)
        self.app.pad = Mock()
        self.app.sfx = Mock()
        self.app.store = Mock(worlds={})
        self.app.store.settings = dict(players=humans, cpu=cpu, diff=1, ff=False)
        self.app.start_game()

    def press(self, first, second=''):
        self.app.pad.pressed = [{key: key == action for key in main.ACTIONS}
                                for action in (first, second)]
        self.app.update_roster()

    def test_all_suits_survive_respawn_and_planet_change(self):
        for index in range(len(troopers.NAMES)):
            self.start(1)
            if index >= 3:
                self.press('down')
            for _ in range(index % 3):
                self.press('right')
            self.press('act')
            g = self.app.g
            self.assertEqual(len(g.players), 1)
            g.players[0].reset_pos(*g.ex)
            g.next_planet()
            self.assertEqual(g.players[0].suit, index)

    def test_cpu_ready_without_input(self):
        with patch.object(main.random, 'randrange', return_value=5) as roll:
            self.start(1, True)
            roll.assert_called_once_with(len(troopers.NAMES))
        self.press('act')
        buddy = self.app.g.players[1]
        self.assertTrue(buddy.cpu)
        self.assertEqual(buddy.suit, 5)

    def test_shared_choice_and_undo(self):
        self.start(2)
        self.press('act', 'left')
        self.assertIsNone(self.app.g)
        self.press('fr', 'act')
        self.assertEqual(self.app.ready, [False, True])
        self.press('act')
        self.assertEqual([p.suit for p in self.app.g.players], [0, 0])
