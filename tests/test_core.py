import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "extension/python/pythonpath"))
import calc_checkboxes_core as core  # noqa: E402


class CoreTest(unittest.TestCase):
    def test_next_state(self):
        self.assertEqual(core.next_state([0]), 1)
        self.assertEqual(core.next_state([1]), 0)
        self.assertEqual(core.next_state([1, 0, 1]), 1, "with a mixture, everything gets ticked")
        self.assertEqual(core.next_state([1, 1.0]), 0)

    def test_only_one_and_zero_are_states(self):
        self.assertTrue(core.is_state(0) and core.is_state(1.0) and core.is_state(True))
        for other in (2, 0.5, -1, "1", "", None):
            self.assertFalse(core.is_state(other), other)

    def test_format(self):
        self.assertTrue(core.is_checkbox_format(core.FORMAT))
        self.assertTrue(core.is_checkbox_format('"☑";;"☐"'), "boxes made by hand count too")
        for other in ("General", "0.00", '"☑ done"', ""):
            self.assertFalse(core.is_checkbox_format(other), other)

    def test_whole_columns_stop_where_the_data_ends(self):
        rows, columns = 1_048_575, 16_383
        self.assertEqual(core.clip((2, 0, 2, rows), 40, 5, rows, columns), (2, 0, 2, 40))
        self.assertEqual(core.clip((0, 3, columns, 3), 40, 5, rows, columns), (0, 3, 5, 3))
        self.assertEqual(core.clip((0, 0, columns, rows), 40, 5, rows, columns), (0, 0, 5, 40))
        self.assertEqual(core.clip((1, 1, 3, 9), 40, 5, rows, columns), (1, 1, 3, 9), "a normal selection is not touched")

    def test_size(self):
        self.assertEqual(core.size((0, 0, 0, 0)), 1)
        self.assertEqual(core.size((1, 1, 3, 9)), 27)
        self.assertEqual(core.size((3, 0, 1, 5)), 0)

    def test_both_languages_say_the_same_things(self):
        self.assertEqual(core.TEXTS["en"].keys(), core.TEXTS["es"].keys())
        self.assertEqual(core.text("es-ES", "skipped", n=1), "Una celda ya tenía otra cosa y se ha dejado como estaba.")
        self.assertIn("3 cells", core.text("de", "skipped", n=3), "other languages get English")
        self.assertIn("3 cells", core.text(None, "skipped", n=3))


if __name__ == "__main__":
    unittest.main()
