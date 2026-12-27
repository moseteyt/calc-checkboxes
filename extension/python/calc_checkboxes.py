"""Clickable checkboxes for the cells of LibreOffice Calc."""

import traceback

import uno
import unohelper
from com.sun.star.awt import XEnhancedMouseClickHandler, XKeyHandler
from com.sun.star.awt.Key import SPACE
from com.sun.star.awt.MouseButton import LEFT
from com.sun.star.beans import PropertyValue
from com.sun.star.frame import XStatusListener
from com.sun.star.frame.InfobarType import INFO
from com.sun.star.lang import Locale, XServiceInfo
from com.sun.star.sheet.CellFlags import DATETIME, FORMULA, STRING, VALUE
from com.sun.star.sheet.FillDateMode import FILL_DATE_DAY
from com.sun.star.sheet.FillDirection import TO_BOTTOM
from com.sun.star.sheet.FillMode import SIMPLE
from com.sun.star.sheet.FormulaResult import VALUE as NUMERIC_RESULT
from com.sun.star.task import XJob, XJobExecutor
from com.sun.star.util import URL
from com.sun.star.util.NumberFormat import LOGICAL

import calc_checkboxes_core as core

COMMANDS = "io.github.moseteyt.CalcCheckboxes"
JOB = "io.github.moseteyt.CalcCheckboxes.Job"
SETTINGS = "/io.github.moseteyt.calccheckboxes/Settings"
CALC = "com.sun.star.sheet.SpreadsheetDocument"
INFOBAR = "calc-checkboxes"

CENTER = uno.Enum("com.sun.star.table.CellHoriJustify", "CENTER")
STANDARD = uno.Enum("com.sun.star.table.CellHoriJustify", "STANDARD")


# ---- Settings and messages ----------------------------------------------------------------------


def configuration(ctx, path, writable=False):
    provider = ctx.ServiceManager.createInstanceWithContext("com.sun.star.configuration.ConfigurationProvider", ctx)
    kind = "ConfigurationUpdateAccess" if writable else "ConfigurationAccess"
    return provider.createInstanceWithArguments(
        f"com.sun.star.configuration.{kind}", (PropertyValue("nodepath", 0, path, 0),)
    )


def needs_double_click(ctx):
    return bool(configuration(ctx, SETTINGS).getByName("DoubleClick"))


def say(ctx, view, key, **values):
    """A bar above the sheet: it informs without getting in the way."""
    language = configuration(ctx, "/org.openoffice.Setup/L10N").getByName("ooLocale")
    if view.hasInfobar(INFOBAR):
        view.removeInfobar(INFOBAR)
    if key:
        view.appendInfobar(INFOBAR, core.text(language, "title"), core.text(language, key, **values), INFO, (), True)


class undoable:
    """Everything done inside is a single step of Edit > Undo."""

    def __init__(self, ctx, doc, key):
        language = configuration(ctx, "/org.openoffice.Setup/L10N").getByName("ooLocale")
        self.doc, self.title = doc, core.text(language, key)

    def __enter__(self):
        self.doc.UndoManager.enterUndoContext(self.title)
        self.doc.lockControllers()

    def __exit__(self, *_):
        self.doc.unlockControllers()
        self.doc.UndoManager.leaveUndoContext()


# ---- Cells --------------------------------------------------------------------------------------


def address(cell):
    a = cell.CellAddress
    return a.Sheet, a.Column, a.Row


def corners(cells):
    a = cells.RangeAddress
    return a.StartColumn, a.StartRow, a.EndColumn, a.EndRow


def selected_ranges(doc):
    """The selected areas of the active sheet, or nothing when a picture or a chart is selected."""
    selection = doc.CurrentSelection
    if selection is None:
        return []
    if selection.supportsService("com.sun.star.sheet.SheetCellRanges"):
        return [selection.getByIndex(i) for i in range(selection.Count)]
    if selection.supportsService("com.sun.star.sheet.SheetCellRange"):
        return [selection]
    return []


def clipped(cells):
    sheet = cells.Spreadsheet
    used = sheet.createCursor()
    used.gotoEndOfUsedArea(False)
    area = core.clip(
        corners(cells), used.RangeAddress.EndRow, used.RangeAddress.EndColumn, sheet.Rows.Count - 1, sheet.Columns.Count - 1
    )
    return sheet.getCellRangeByPosition(*area) if core.size(area) else None


def pieces(cells, answer):
    """The areas that a question about some cells found. Asked about an empty D2, LibreOffice 24.2 may
    answer with B2, so whatever is outside of the cells is dropped."""
    answer = answer.queryIntersection(cells.RangeAddress)
    return [answer.getByIndex(i) for i in range(answer.Count)]


def has_box(doc, cells):
    return core.is_checkbox_format(doc.NumberFormats.getByKey(cells.NumberFormat).FormatString)


def can_change(cells):
    return not (cells.Spreadsheet.isProtected() and cells.CellProtection.IsLocked)


def is_box(doc, cell):
    """A box that a click may change: a plain 1 or 0. The result of a formula is not."""
    return cell.Type.value == "VALUE" and core.is_state(cell.Value) and has_box(doc, cell)


def boxes_in(doc, cells):
    """The ticked and unticked boxes inside, as areas in which every cell is a box."""
    for numbers in pieces(cells, cells.queryContentCells(VALUE)):
        alike = numbers.getCellFormatRanges()
        for i in range(alike.Count):
            part = alike.getByIndex(i)
            if not has_box(doc, part) or not can_change(part):
                continue
            rows = part.getDataArray()
            if all(core.is_state(v) for row in rows for v in row):
                yield part, rows
                continue
            left, top, _, _ = corners(part)
            for r, row in enumerate(rows):
                for c, value in enumerate(row):
                    if core.is_state(value):
                        yield part.Spreadsheet.getCellRangeByPosition(left + c, top + r, left + c, top + r), ((value,),)


def fill(cells, value):
    left, top, right, bottom = corners(cells)
    cells.setDataArray(((value,) * (right - left + 1),) * (bottom - top + 1))


def fill_empty(cells):
    """Writes a 0 in every cell. Undoing a setDataArray would leave the zeros there (LibreOffice 26.8)."""
    left, top, right, bottom = corners(cells)
    for column in range(right - left + 1):
        cells.getCellByPosition(column, 0).Value = 0
    if bottom > top:
        cells.fillSeries(TO_BOTTOM, SIMPLE, FILL_DATE_DAY, 0, 0)


def box_format(doc):
    """In the language of the system: with a fixed one, Excel files would carry a language mark."""
    return doc.NumberFormats.addNewConverted(core.FORMAT, Locale("en", "US", ""), Locale())


# ---- What the menu and the mouse do -------------------------------------------------------------


def toggle(ctx, doc, ranges):
    found = [box for cells in ranges for box in boxes_in(doc, cells)]
    if not found:
        return False
    state = core.next_state(value for _, rows in found for row in rows for value in row)
    with undoable(ctx, doc, "undo_toggle"):
        for cells, _ in found:
            fill(cells, state)
    return True


def visible_part(cells):
    """Leaves out the cells hidden under a merged one: a 0 in there would spoil the counts."""
    if not cells.IsMerged:
        return [cells]
    left, top, right, bottom = corners(cells)
    sheet, seen = cells.Spreadsheet, []
    for row in range(top, bottom + 1):
        for column in range(left, right + 1):
            cell = sheet.getCellByPosition(column, row)
            cursor = sheet.createCursorByRange(cell)
            cursor.collapseToMergedArea()
            if corners(cursor)[:2] == (column, row):
                seen.append(sheet.getCellRangeByPosition(column, row, column, row))
    return seen


def insert(ctx, view):
    doc = view.Model
    areas = [area for area in map(clipped, selected_ranges(doc)) if area]
    if not areas:
        return say(ctx, view, "select")
    if view.ActiveSheet.isProtected():
        return say(ctx, view, "protected")
    if sum(core.size(corners(area)) for area in areas) > core.MAX_CELLS:
        return say(ctx, view, "too_many", n=core.MAX_CELLS)

    empty, boxes, skipped = [], [], 0
    for area in (part for whole in areas for part in visible_part(whole)):
        blank = pieces(area, area.queryEmptyCells())
        numbers = []
        for piece in pieces(area, area.queryContentCells(VALUE)):
            left, top, _, _ = corners(piece)
            rows = piece.getDataArray()
            if all(core.is_state(v) for row in rows for v in row):
                numbers.append(piece)
                continue
            for r, row in enumerate(rows):
                for c, value in enumerate(row):
                    if core.is_state(value):
                        numbers.append(piece.Spreadsheet.getCellRangeByPosition(left + c, top + r, left + c, top + r))
                    else:
                        skipped += 1
        # The result of a formula can be shown as a box too, but clicking on it changes nothing.
        results = pieces(area, area.queryFormulaCells(NUMERIC_RESULT))
        skipped += sum(core.size(corners(p)) for p in pieces(area, area.queryContentCells(STRING | DATETIME)))
        skipped += sum(core.size(corners(p)) for p in pieces(area, area.queryContentCells(FORMULA)))
        skipped -= sum(core.size(corners(p)) for p in results)
        empty += blank
        boxes += blank + numbers + results

    if boxes:
        key = box_format(doc)
        with undoable(ctx, doc, "undo_insert"):
            for cells in boxes:
                cells.NumberFormat = key
                cells.HoriJustify = CENTER
            for cells in empty:
                fill_empty(cells)
    say(ctx, view, "skipped" if skipped else None, n=skipped)


def remove(ctx, view):
    """Back to plain TRUE and FALSE. Deleting the cells, as always, takes everything away."""
    doc = view.Model
    found = []
    for cells in filter(None, map(clipped, selected_ranges(doc))):
        alike = cells.getCellFormatRanges()
        found += [alike.getByIndex(i) for i in range(alike.Count) if has_box(doc, alike.getByIndex(i))]
    found = [cells for cells in found if can_change(cells)]
    if not found:
        return say(ctx, view, "none")
    with undoable(ctx, doc, "undo_remove"):
        for cells in found:
            cells.NumberFormat = doc.NumberFormats.getStandardFormat(LOGICAL, doc.CharLocale)
            cells.HoriJustify = STANDARD
    say(ctx, view, None)


def switch_click(ctx, view):
    settings = configuration(ctx, SETTINGS, writable=True)
    double = not settings.getByName("DoubleClick")
    settings.setPropertyValue("DoubleClick", double)
    settings.commitChanges()
    say(ctx, view, "double" if double else "single")


# ---- Mouse and keyboard -------------------------------------------------------------------------


class Watcher(unohelper.Base, XEnhancedMouseClickHandler, XKeyHandler):
    """Listens to one window. Answering True or False means different things to each listener."""

    def __init__(self, ctx, view):
        self.ctx, self.view = ctx, view
        self.pressed = None

    # Mouse: False means "I took care of it".

    def mousePressed(self, event):
        self.pressed = None
        try:
            if event.Buttons != LEFT or event.Modifiers or not self.is_editable_box(event.Target):
                return True
            if event.ClickCount == 1:
                self.pressed = address(event.Target)
                return True
            # Calc would open the cell to edit its number on a double click.
            if not self.in_selection(event.Target):
                return True
            if event.ClickCount == 2 or not needs_double_click(self.ctx):
                toggle(self.ctx, self.view.Model, [event.Target])
            return False
        except Exception:
            traceback.print_exc()
            return True

    def mouseReleased(self, event):
        pressed, self.pressed = self.pressed, None
        try:
            # Dragging from a box ends in another cell. Clicking while a formula is being written picks
            # a reference: the selection stays in the cell of the formula.
            if (
                pressed is not None
                and event.Target is not None
                and event.Target.supportsService("com.sun.star.sheet.SheetCell")
                and address(event.Target) == pressed
                and self.in_selection(event.Target)
                and not needs_double_click(self.ctx)
            ):
                toggle(self.ctx, self.view.Model, [event.Target])
        except Exception:
            traceback.print_exc()
        return True

    # Keyboard: True means "I took care of it".

    def keyPressed(self, event):
        try:
            if event.KeyCode != SPACE or event.Modifiers:
                return False
            ranges = selected_ranges(self.view.Model)
            if not ranges or not any(True for cells in ranges for _ in boxes_in(self.view.Model, cells)):
                return False
            if self.is_typing():
                return False
            return toggle(self.ctx, self.view.Model, ranges)
        except Exception:
            traceback.print_exc()
            return False

    def keyReleased(self, event):
        return False

    def disposing(self, source):
        """The window is closing. By itself, LibreOffice only says goodbye to the listeners of the mouse
        when the window is already half destroyed, so they are taken off here, while it is still whole."""
        view, self.view = self.view, None
        if view is not None:
            watchers.remove(self)
            view.removeEnhancedMouseClickHandler(self)
            view.removeKeyHandler(self)

    # Tools

    def is_editable_box(self, target):
        doc = self.view.Model
        return (
            target is not None
            and target.supportsService("com.sun.star.sheet.SheetCell")
            and not doc.isReadonly()
            and is_box(doc, target)
            and can_change(target)
        )

    def in_selection(self, cell):
        """Not only the selected cell: a click inside a selected block does not undo the block until later."""
        a = cell.CellAddress
        return any(
            area.StartColumn <= a.Column <= area.EndColumn and area.StartRow <= a.Row <= area.EndRow
            for area in (cells.RangeAddress for cells in selected_ranges(self.view.Model))
        )

    def is_typing(self):
        """Superscript is for part of a text, so Calc only offers it while a cell is being edited."""
        return command_enabled(self.ctx, self.view.Frame, ".uno:SuperScript")


class Status(unohelper.Base, XStatusListener):
    enabled = True

    def statusChanged(self, event):
        self.enabled = event.IsEnabled

    def disposing(self, source):
        pass


def command_enabled(ctx, frame, command):
    url = URL()
    url.Complete = command
    _, url = ctx.ServiceManager.createInstanceWithContext("com.sun.star.util.URLTransformer", ctx).parseStrict(url)
    dispatcher = frame.queryDispatch(url, "_self", 0)
    if dispatcher is None:
        return False
    status = Status()
    dispatcher.addStatusListener(status, url)
    dispatcher.removeStatusListener(status, url)
    return status.enabled


watchers = []


def watch(ctx, doc):
    if doc is None or not doc.supportsService(CALC):
        return
    views = doc.getControllers()
    while views.hasMoreElements():
        view = views.nextElement()
        # The print preview is a view too, but there is nothing to click in it.
        if not hasattr(view, "addEnhancedMouseClickHandler") or any(w.view == view for w in watchers):
            continue
        watcher = Watcher(ctx, view)
        watchers.append(watcher)
        view.addEventListener(watcher)
        view.addEnhancedMouseClickHandler(watcher)
        view.addKeyHandler(watcher)


# ---- What LibreOffice calls ---------------------------------------------------------------------


class Commands(unohelper.Base, XJobExecutor, XServiceInfo):
    """The entries of the menus."""

    def __init__(self, ctx):
        self.ctx = ctx

    def trigger(self, command):
        desktop = self.ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", self.ctx)
        doc = desktop.getCurrentComponent()
        if doc is None or not doc.supportsService(CALC):
            return
        action = {"insert": insert, "remove": remove, "click": switch_click}.get(command)
        if action:
            watch(self.ctx, doc)
            action(self.ctx, doc.CurrentController)

    def getImplementationName(self):
        return COMMANDS

    def supportsService(self, name):
        return name in self.getSupportedServiceNames()

    def getSupportedServiceNames(self):
        return (COMMANDS,)


class Job(unohelper.Base, XJob, XServiceInfo):
    """Runs every time a window with a spreadsheet opens."""

    def __init__(self, ctx):
        self.ctx = ctx

    def execute(self, arguments):
        try:
            for argument in arguments:
                if argument.Name == "Environment":
                    for value in argument.Value:
                        if value.Name == "Model":
                            watch(self.ctx, value.Value)
        except Exception:
            traceback.print_exc()

    def getImplementationName(self):
        return JOB

    def supportsService(self, name):
        return name in self.getSupportedServiceNames()

    def getSupportedServiceNames(self):
        return (JOB,)


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(Commands, COMMANDS, (COMMANDS,))
g_ImplementationHelper.addImplementation(Job, JOB, (JOB,))
