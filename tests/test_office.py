"""Uses the extension inside a real LibreOffice, without a screen."""

import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from office import Office  # noqa: E402

INSERT = "service:io.github.moseteyt.CalcCheckboxes?insert"
REMOVE = "service:io.github.moseteyt.CalcCheckboxes?remove"
BAR = "calc-checkboxes"

X = "http://schemas.openxmlformats.org/"
SMALLEST_WORKBOOK = {
    "[Content_Types].xml": f'''<Types xmlns="{X}package/2006/content-types">
        <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
        <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
        <Override PartName="/xl/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
        </Types>''',
    "_rels/.rels": f'''<Relationships xmlns="{X}package/2006/relationships">
        <Relationship Id="r1" Type="{X}officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
        </Relationships>''',
    "xl/workbook.xml": f'''<workbook xmlns="{X}spreadsheetml/2006/main" xmlns:r="{X}officeDocument/2006/relationships">
        <sheets><sheet name="List" sheetId="1" r:id="r1"/></sheets></workbook>''',
    "xl/_rels/workbook.xml.rels": f'''<Relationships xmlns="{X}package/2006/relationships">
        <Relationship Id="r1" Type="{X}officeDocument/2006/relationships/worksheet" Target="sheet1.xml"/>
        </Relationships>''',
    "xl/sheet1.xml": f'''<worksheet xmlns="{X}spreadsheetml/2006/main"><sheetData>ROWS</sheetData></worksheet>''',
}


class OfficeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.office = Office()

    @classmethod
    def tearDownClass(cls):
        output = cls.office.output()
        cls.office.close()
        assert "Traceback" not in output, output

    def setUp(self):
        self.doc = self.office.open()
        self.sheet = self.doc.Sheets.getByIndex(0)

    def tearDown(self):
        self.office.shut(self.doc)

    def cell(self, name):
        return self.sheet.getCellRangeByName(name)

    def shown(self, name):
        return self.cell(name).String

    def run_on(self, name, command):
        self.doc.CurrentController.select(self.cell(name))
        self.office.command(self.doc, command)

    def test_empty_cells_become_unticked_boxes(self):
        self.run_on("B2:B4", INSERT)
        self.assertEqual([self.shown(c) for c in ("B1", "B2", "B4", "B5")], ["", "☐", "☐", ""])
        self.assertEqual(self.cell("B3").Value, 0)
        self.assertEqual(self.cell("B3").Type.value, "VALUE")
        self.assertEqual(self.cell("B3").HoriJustify.value, "CENTER")

    def test_formulas_see_ordinary_values(self):
        self.run_on("A1:A5", INSERT)
        self.cell("A2").Value = self.cell("A5").Value = 1
        for formula, expected in (("=SUM(A1:A5)", 2), ("=COUNTIF(A1:A5;1)", 2), ("=COUNTIF(A1:A5;TRUE())", 2), ('=IF(A2;10;20)', 10), ('=IF(A1;10;20)', 20)):
            self.cell("C1").Formula = formula
            self.assertEqual(self.cell("C1").Value, expected, formula)

    def test_other_data_is_left_alone(self):
        self.cell("A1").String = "milk"
        self.cell("A2").Value = 7
        self.cell("A3").Value = 1
        self.cell("A4").Formula = "=2>1"
        self.cell("A5").Formula = '="text"'
        self.cell("A7").Formula = "2026-02-28"
        self.run_on("A1:A7", INSERT)
        self.assertEqual([self.shown(f"A{n}") for n in range(1, 7)], ["milk", "7", "☑", "☑", "text", "☐"])
        self.assertEqual(self.cell("A4").Formula, "=2>1")
        self.assertNotIn("☐", self.shown("A7"))
        self.assertTrue(self.doc.CurrentController.hasInfobar(BAR), "it says that some cells were skipped")

    def test_only_the_selected_cells_change(self):
        """Asked about the empty D2, LibreOffice 24.2 answers with B2."""
        for row in range(2, 7):
            self.cell(f"B{row}").Value = 1
        self.run_on("D2", INSERT)
        self.assertEqual([self.shown(c) for c in ("B2", "D2")], ["1", "☐"])

    def test_the_checkboxes_of_excel_become_boxes(self):
        """Excel saves them as TRUE and FALSE."""
        path = self.office.home / "from-excel.xlsx"
        rows = "".join(f'<row r="{r}"><c r="A{r}" t="b"><v>{v}</v></c></row>' for r, v in ((1, 1), (2, 0)))
        with zipfile.ZipFile(path, "w") as book:
            for name, content in SMALLEST_WORKBOOK.items():
                book.writestr(name, content.replace("ROWS", rows))
        self.office.shut(self.doc)
        self.doc = self.office.open(path.as_uri())
        self.sheet = self.doc.Sheets.getByIndex(0)
        self.assertEqual([self.shown("A1"), self.shown("A2")], ["TRUE", "FALSE"])
        self.run_on("A1:A2", INSERT)
        self.assertEqual([self.shown("A1"), self.shown("A2")], ["☑", "☐"])

    def test_opening_and_closing_many_documents(self):
        """Whatever the extension keeps about a window must be gone, in the right thread, when the window goes."""
        for _ in range(40):
            doc = self.office.open()
            doc.CurrentController.select(doc.Sheets.getByIndex(0).getCellRangeByName("A1:A3"))
            self.office.command(doc, INSERT)
            self.office.shut(doc)
        self.assertIsNone(self.office.process.poll(), "LibreOffice is still running")

    def test_nothing_to_say_when_everything_went_well(self):
        self.run_on("A1:A3", INSERT)
        self.assertFalse(self.doc.CurrentController.hasInfobar(BAR))

    def test_whole_column_stops_at_the_last_row_in_use(self):
        self.cell("A1:A4").setDataArray((("a",), ("b",), ("c",), ("d",)))
        self.run_on("B1:B1048576", INSERT)
        self.assertEqual([self.shown(c) for c in ("B1", "B4", "B5")], ["☐", "☐", ""])

    def test_several_areas_at_once(self):
        areas = self.doc.createInstance("com.sun.star.sheet.SheetCellRanges")
        for name in ("A1:A2", "C3"):
            areas.addRangeAddress(self.cell(name).RangeAddress, False)
        self.doc.CurrentController.select(areas)
        self.office.command(self.doc, INSERT)
        self.assertEqual([self.shown(c) for c in ("A1", "A2", "C3", "B1")], ["☐", "☐", "☐", ""])

    def test_merged_cells_hold_a_single_box(self):
        self.cell("A1:B2").merge(True)
        self.run_on("A1:B3", INSERT)
        self.cell("D1").Formula = "=COUNT(A1:B3)"
        self.assertEqual(self.cell("D1").Value, 3, "the merged one, A3 and B3")

    def test_undo_is_one_step(self):
        self.cell("A2").Value = 1
        self.run_on("A1:A500", INSERT)
        self.assertEqual(self.shown("A2"), "☑")
        self.doc.UndoManager.undo()
        self.assertEqual([self.shown("A1"), self.shown("A2"), self.shown("A500")], ["", "1", ""])
        self.assertEqual(self.cell("A500").Type.value, "EMPTY")

    def test_back_to_true_and_false(self):
        self.run_on("A1:A2", INSERT)
        self.cell("A2").Value = 1
        self.cell("A3").Value = 5
        self.run_on("A1:A3", REMOVE)
        self.assertEqual([self.shown(f"A{n}") for n in (1, 2, 3)], ["FALSE", "TRUE", "5"])
        self.run_on("A1:A3", REMOVE)
        self.assertTrue(self.doc.CurrentController.hasInfobar(BAR), "it says that there are none left")

    def test_a_protected_sheet_is_respected(self):
        self.sheet.protect("")
        self.run_on("A1", INSERT)
        self.assertEqual(self.shown("A1"), "")
        self.assertTrue(self.doc.CurrentController.hasInfobar(BAR))

    def test_boxes_survive_in_the_file(self):
        for extension, filter_name in (("ods", "calc8"), ("xlsx", "Calc MS Excel 2007 XML")):
            with self.subTest(extension):
                self.run_on("A1:A2", INSERT)
                self.cell("A2").Value = 1
                path = self.office.home / f"list.{extension}"
                self.doc.storeToURL(path.as_uri(), self.properties(FilterName=filter_name))
                copy = self.office.open(path.as_uri(), Hidden=True)
                try:
                    sheet = copy.Sheets.getByIndex(0)
                    self.assertEqual([sheet.getCellRangeByName(c).String for c in ("A1", "A2")], ["☐", "☑"])
                finally:
                    self.office.shut(copy)

    def test_excel_gets_plain_numbers_and_a_format_it_understands(self):
        self.run_on("A1", INSERT)
        path = self.office.home / "plain.xlsx"
        self.doc.storeToURL(path.as_uri(), self.properties(FilterName="Calc MS Excel 2007 XML"))
        with zipfile.ZipFile(path) as book:
            sheet, styles = (book.read(f"xl/{name}").decode("utf-8") for name in ("worksheets/sheet1.xml", "styles.xml"))
        self.assertRegex(sheet, r'<c r="A1"[^>]*><v>0</v></c>')
        self.assertIn(r'formatCode="[=1]\☑;[=0]\☐;General"', styles)
        self.assertFalse([n for n in zipfile.ZipFile(path).namelist() if "vba" in n.lower()], "no macros")

    @staticmethod
    def properties(**values):
        from com.sun.star.beans import PropertyValue

        return tuple(PropertyValue(k, 0, v, 0) for k, v in values.items())


if __name__ == "__main__":
    unittest.main()
