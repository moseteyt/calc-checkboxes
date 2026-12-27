# calc-checkboxes

A LibreOffice extension that puts checkboxes in the cells of Calc: insert them from the menu and tick them with a click, as in Google Sheets or Excel.

**English** · [Español](README.es.md)

![A shopping list in Calc with a column of checkboxes, some of them ticked](docs/screenshot.png)

## Why

It has been [requested since 2020](https://bugs.documentfoundation.org/show_bug.cgi?id=133417) in LibreOffice's bug tracker, and people keep opening the same request again, the last time in August 2026. Whoever opened it counted thirteen steps to get a single working box with the form controls that Calc already has.

There is a macro in the forums that does it with a double click. On 27 December 2026 I found no extension for this, neither in LibreOffice's extension site nor on GitHub.

## Install

1. Download `calc-checkboxes.oxt` from the [latest release](https://github.com/moseteyt/calc-checkboxes/releases/latest).
2. Open it with LibreOffice (or *Tools ▸ Extensions ▸ Add*) and restart LibreOffice.

It needs LibreOffice 7.0 or newer. On Linux, if you installed LibreOffice from your distribution, you may also need its Python bridge: `python3-uno` on Debian and Ubuntu, `libreoffice-pyuno` on Fedora.

## Use

- **Insert:** select the cells and choose *Insert ▸ Checkbox*. If you select whole columns, the boxes stop at the last row in use.
- **Tick or untick:** click on the box, or press the space bar. With several boxes selected, the space bar ticks them all; if they were all ticked, it unticks them.
- **Count:** each box is a 1 or a 0, so ordinary formulas work.

| Formula | Result |
|---|---|
| `=SUM(B2:B20)` | how many are ticked |
| `=SUM(B2:B20)/COUNT(B2:B20)` | how much is done (give it a percentage format) |
| `=IF(B2;"Done";"Pending")` | a text depending on the box |

To cross out what is done, use *Format ▸ Conditional ▸ Condition* with the formula `$B2=1` and a style with strikethrough.

*Insert ▸ Checkbox options* can turn the boxes back into TRUE and FALSE, and can ask for a double click instead of one if you tick things by accident.

## Good to know

- **The file needs no macros or extension.** A box is a number with a format that draws it. Whoever opens the file without this extension, in LibreOffice or Excel, sees the boxes and can change them by typing 1 or 0.
- **It does not overwrite anything.** Cells with text, dates or other numbers are left alone, and it tells you how many. Protected cells do not change. Everything can be undone in one step.
- The result of a formula can be shown as a box too. Clicking on it does nothing.

## Limits

- Clicking anywhere in the cell changes the box, not only on the drawing. To select a cell without changing it, use the arrow keys, drag, or Ctrl + click.
- In Excel the boxes are seen but cannot be clicked. In the other direction, Excel's own checkboxes reach Calc as TRUE and FALSE: select them and use *Insert ▸ Checkbox* to see them as boxes.
- The boxes are characters (☑ and ☐), so their exact look depends on the fonts of each computer.
- It does not work in Collabora Online or in the mobile apps, where extensions like this one cannot be installed.
- A click is a change: a file opened just to look at it can end up modified. Open it as read-only if that worries you.

## Privacy

It does not connect to the Internet or store anything about your files. It only remembers whether you prefer one click or two.

## Development

```
python3 build.py                              # makes dist/calc-checkboxes.oxt
python3 -m unittest tests/test_core.py        # the rules, without LibreOffice
python3 -m unittest tests/test_office.py      # inside a real LibreOffice, without a screen
python3 -m unittest tests/test_screen.py      # with a real mouse and keyboard on a virtual screen (Linux)
```

The last two start LibreOffice with a profile of their own, so they do not touch yours. Set `SOFFICE` if it is not in the path, and use the Python that comes with LibreOffice if yours does not have the `uno` module. GitHub runs them on Linux, Windows and macOS.

## License

[MIT](LICENSE)
