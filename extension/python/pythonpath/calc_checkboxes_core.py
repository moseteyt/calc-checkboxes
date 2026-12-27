"""What a checkbox is. Nothing here knows about LibreOffice.

A checkbox is an ordinary 1 or 0 with a number format that draws it as a box. The file needs no
macros, formulas see a normal number, and whoever opens it without the extension still sees the boxes.
"""

CHECKED = "\u2611"
UNCHECKED = "\u2610"

# Any other number is shown as it is: pretending that a 7 is a ticked box would hide a mistake.
FORMAT = f'[=1]"{CHECKED}";[=0]"{UNCHECKED}";General'

MAX_CELLS = 100_000


def is_checkbox_format(code):
    return CHECKED in code and UNCHECKED in code


def is_state(value):
    return isinstance(value, (int, float)) and value in (0, 1)


def next_state(values):
    """Ticks everything, unless everything was ticked already."""
    return 0.0 if all(value == 1 for value in values) else 1.0


def clip(area, last_used_row, last_used_column, max_row, max_column):
    """Whole columns or rows are cut where the data ends. Areas are (left, top, right, bottom)."""
    left, top, right, bottom = area
    if top == 0 and bottom >= max_row:
        bottom = last_used_row
    if left == 0 and right >= max_column:
        right = last_used_column
    return left, top, right, bottom


def size(area):
    left, top, right, bottom = area
    return max(0, right - left + 1) * max(0, bottom - top + 1)


TEXTS = {
    "en": {
        "undo_insert": "Insert checkboxes",
        "undo_toggle": "Tick or untick",
        "undo_remove": "Remove checkboxes",
        "title": "Checkboxes",
        "skipped_one": "One cell already had something else in it and was left alone.",
        "skipped": "{n} cells already had something else in them and were left alone.",
        "too_many": "That is more than {n} cells. Select fewer and try again.",
        "protected": "This sheet is protected, so no boxes can be added.",
        "select": "Select the cells where you want the boxes and try again.",
        "none": "There are no checkboxes in the selection.",
        "single": "From now on, one click ticks or unticks a box.",
        "double": "From now on, boxes need a double click. A single click only selects the cell.",
    },
    "es": {
        "undo_insert": "Insertar casillas",
        "undo_toggle": "Marcar o desmarcar",
        "undo_remove": "Quitar casillas",
        "title": "Casillas",
        "skipped_one": "Una celda ya tenía otra cosa y se ha dejado como estaba.",
        "skipped": "{n} celdas ya tenían otra cosa y se han dejado como estaban.",
        "too_many": "Son más de {n} celdas. Selecciona menos y vuelve a intentarlo.",
        "protected": "Esta hoja está protegida, así que no se pueden añadir casillas.",
        "select": "Selecciona las celdas donde quieres las casillas y vuelve a intentarlo.",
        "none": "En la selección no hay casillas.",
        "single": "A partir de ahora, un clic marca o desmarca la casilla.",
        "double": "A partir de ahora, las casillas necesitan doble clic. Un clic solo selecciona la celda.",
    },
}


def text(language, key, **values):
    table = TEXTS.get((language or "en").split("-")[0].lower(), TEXTS["en"])
    if key == "skipped" and values.get("n") == 1:
        key = "skipped_one"
    return table[key].format(**values)
