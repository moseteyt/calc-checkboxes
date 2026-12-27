"""Clicks and types on the extension like a person, on a virtual screen."""

import os
import shutil
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from office import Office  # noqa: E402
from screen import Screen  # noqa: E402

INSERT = "service:io.github.moseteyt.CalcCheckboxes?insert"
CLICK = "service:io.github.moseteyt.CalcCheckboxes?click"


@unittest.skipUnless(shutil.which("Xvfb"), "Xvfb is not installed")
class ScreenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.screen = Screen()
        cls.office = Office(cls.screen.name)

    @classmethod
    def tearDownClass(cls):
        output = cls.office.output()
        cls.office.close()
        cls.screen.close()
        assert "Traceback" not in output, output

    def setUp(self):
        self.doc = self.office.open()
        self.view = self.doc.CurrentController
        self.sheet = self.doc.Sheets.getByIndex(0)
        window = self.view.Frame.ContainerWindow
        window.setPosSize(0, 0, 1100, 720, 15)
        window.setFocus()
        self.view.select(self.cell("B2:B6"))
        self.office.command(self.doc, INSERT)
        self.view.select(self.cell("D1"))
        time.sleep(0.6)  # Two quick clicks from different tests must not add up to a double click.

    def tearDown(self):
        self.doc.close(True)

    # Tools

    def cell(self, name):
        return self.sheet.getCellRangeByName(name)

    def column(self):
        return "".join(self.cell(f"B{n}").String for n in range(2, 7))

    def wait(self, condition, seconds=15):
        end = time.time() + seconds
        while True:
            value = condition()
            if value or time.time() > end:
                return value
            time.sleep(0.05)

    def expect(self, wanted):
        self.wait(lambda: self.column() == wanted)
        self.assertEqual(self.column(), wanted)

    def stays(self, wanted):
        time.sleep(0.7)
        self.assertEqual(self.column(), wanted)

    def middle(self, name):
        """Where the cell is on the screen, in pixels."""
        paper, screen = self.view.VisibleArea, self.view.VisibleAreaOnScreen
        cell = self.cell(name)
        x = cell.Position.X + cell.Size.Width / 2 - paper.X
        y = cell.Position.Y + cell.Size.Height / 2 - paper.Y
        return screen.X + x * screen.Width / paper.Width, screen.Y + y * screen.Height / paper.Height

    # Tests

    def test_a_click_ticks_and_another_one_unticks(self):
        self.screen.click(*self.middle("B3"))
        self.expect("☐☑☐☐☐")
        time.sleep(0.6)
        self.screen.click(*self.middle("B3"))
        self.expect("☐☐☐☐☐")
        if os.environ.get("SHOTS"):
            self.pictures(Path(os.environ["SHOTS"]))

    def test_the_first_click_after_inserting_works(self):
        self.view.select(self.cell("B2:B6"))
        self.screen.click(*self.middle("B4"))
        self.expect("☐☐☑☐☐")
        self.assertEqual(self.doc.CurrentSelection.AbsoluteName, "$Sheet1.$B$4")

    def test_two_quick_clicks_do_not_open_the_cell(self):
        self.screen.click(*self.middle("B3"), times=2)
        self.stays("☐☐☐☐☐")
        self.screen.key("space")
        self.expect("☐☑☐☐☐")
        self.screen.key("Down")
        self.wait(lambda: self.doc.CurrentSelection.AbsoluteName == "$Sheet1.$B$4")
        self.assertEqual(self.doc.CurrentSelection.AbsoluteName, "$Sheet1.$B$4", "the cell was not being edited")

    def test_dragging_only_selects(self):
        self.screen.drag(self.middle("B3"), self.middle("B5"))
        self.stays("☐☐☐☐☐")
        self.assertEqual(self.doc.CurrentSelection.AbsoluteName, "$Sheet1.$B$3:$B$5")
        self.screen.key("space")
        self.expect("☐☑☑☑☐")
        self.screen.key("space")
        self.expect("☐☐☐☐☐")

    def test_ctrl_and_shift_clicks_only_select(self):
        self.screen.click(*self.middle("D2"))
        for modifier in ("Control_L", "Shift_L"):
            self.hold(modifier, True)
            self.screen.click(*self.middle("B4"))
            self.hold(modifier, False)
            self.stays("☐☐☐☐☐")

    def test_clicking_while_writing_a_formula_picks_the_cell(self):
        self.screen.click(*self.middle("D5"))
        self.wait(lambda: self.doc.CurrentSelection.AbsoluteName == "$Sheet1.$D$5")
        self.screen.key("equal")
        time.sleep(0.3)
        self.screen.click(*self.middle("B3"))
        self.stays("☐☐☐☐☐")
        self.screen.key("Return")
        self.wait(lambda: self.cell("D5").Formula == "=B3")
        self.assertEqual(self.cell("D5").Formula, "=B3")

    def test_space_is_just_a_space_while_typing(self):
        self.cell("B3").Value = 1
        self.view.select(self.cell("B4"))
        time.sleep(0.3)
        for key in ("a", "space", "b", "Return"):
            self.screen.key(key)
        self.wait(lambda: self.cell("B4").String == "a b")
        self.assertEqual(self.column(), "☐☑a b☐☐")

    def test_space_does_nothing_strange_in_other_cells(self):
        self.view.select(self.cell("D2"))
        time.sleep(0.3)
        for key in ("space", "x", "Return"):
            self.screen.key(key)
        self.wait(lambda: self.cell("D2").String == " x")
        self.assertEqual(self.cell("D2").String, " x")
        self.assertEqual(self.column(), "☐☐☐☐☐")

    def test_locked_cells_and_formulas_do_not_change(self):
        self.cell("B2").Formula = "=1=1"
        self.screen.click(*self.middle("B2"))
        self.stays("☑☐☐☐☐")
        self.assertEqual(self.cell("B2").Formula, "=1=1")
        free = self.cell("B4").CellProtection
        free.IsLocked = False
        self.cell("B4").CellProtection = free
        self.sheet.protect("")
        self.screen.click(*self.middle("B3"))
        self.stays("☑☐☐☐☐")
        time.sleep(0.6)
        self.screen.click(*self.middle("B4"))
        self.expect("☑☐☑☐☐")

    def test_double_click_mode(self):
        self.office.command(self.doc, CLICK)
        try:
            time.sleep(0.6)
            self.screen.click(*self.middle("B5"))
            self.stays("☐☐☐☐☐")
            self.screen.click(*self.middle("B5"), times=2)
            self.expect("☐☐☐☑☐")
        finally:
            self.office.command(self.doc, CLICK)

    def test_a_second_window_of_the_same_file_works_too(self):
        self.office.command(self.doc, ".uno:NewWindow")
        self.wait(lambda: self.doc.CurrentController != self.view)
        self.view = self.doc.CurrentController
        self.view.Frame.ContainerWindow.setPosSize(0, 0, 1100, 720, 15)
        self.view.Frame.ContainerWindow.toFront()
        time.sleep(1)
        self.screen.click(*self.middle("B6"))
        self.expect("☐☐☐☐☑")

    def hold(self, name, down):
        code = self.screen.x11.XKeysymToKeycode(self.screen.display, self.screen.x11.XStringToKeysym(name.encode()))
        self.screen.xtst.XTestFakeKeyEvent(self.screen.display, code, down, 0)
        self.screen.flush()

    def pictures(self, folder):
        folder.mkdir(parents=True, exist_ok=True)
        self.screen.picture(folder / "screen.png")


if __name__ == "__main__":
    unittest.main()
