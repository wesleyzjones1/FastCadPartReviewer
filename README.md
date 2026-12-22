# FastCAD Component Reviewer

A lightweight Windows helper app to review placement designators in FastCAD.

## Screenshots

### Main App Running

![FastCAD Component Reviewer running](photos/Running.png)

### FastCAD In View

![FastCAD view](photos/FastCAD%20view.png)

### Reviewer Stopped/Off State

![Reviewer off state](photos/Off.png)

## What it does

- Takes the whole PARTS LIST at once: in FastCAD type `CF`, box the parts
  list (headings and all), right-click Do It, then press **Paste Parts List**
  (or Ctrl+V in any box). QTY, DESCRIPTION, TYPICAL MANUF P/N and USAGE fill
  in together (`partslist.py` sorts CF's columns out by what is in them).
  Columns can still be pasted one at a time.
- Expands designator ranges such as `C65-C128` into individual components;
  words around a designator are ignored (`SIDE OF C9` counts C9).
- Shows current review progress (`current/total`), current component, its
  description and its manufacturer P/N (the part after the colon:
  `Murata Electronics: GRM21BR60J107ME15L` shows `GRM21BR60J107ME15L`).
- While reviewing, a small card sits over the upper left of FastCAD with the
  same: designator, `2 / 4`, description, manufacturer P/N. It never takes
  the focus. Turn it off under Settings → *Popup over FastCAD*.
- The mouse wheel over any of the four boxes scrolls them all together.
- Lets you configure the zoom value sent after `ZOUT` (default `2.5`).
- Global controls while running:
  - `Space`: next component
  - `D`: next component after comma
  - `S`: next line
  - `Esc`: stop and preserve your place
- The `Start` button becomes `Stop (Esc)` while reviewing.
- Pressing `Stop (Esc)` preserves the current review state so `Start` can resume.
- Press `Reset` to clear the saved review state and start over; press it
  again to clear the lists too, ready for a new parts list.
- On each move, it activates the FastCAD window and sends:
  - `Esc`
  - `ztext`
  - Enter
  - component designator (example: `C01`)
  - Enter
  - `ZOUT`
  - Enter
  - configured zoom value (default `2.5`)
  - Enter
- If FastCAD shows a "multiple matches" dialog after `ztext`, the app waits for you to click the correct result first.
  `ZOUT` and the configured zoom value are sent automatically only after that dialog closes.
- If no chooser dialog appears, the app still waits for FastCAD to resolve the selection before sending `ZOUT`.

## Setup

1. Open a terminal in this folder.
2. Create and activate a virtual environment (recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

## Run

```powershell
python main.py
```

Or double-click `run_app.bat`.

## Build EXE (Standalone)

```powershell
./build_exe.ps1
```

Output:

- `dist/FastCAD-Component-Reviewer.exe`

## Input format

- Line N of every box is row N of the parts list, blank lines included - a
  row with no usage (a PCB, `SEE VIEW.`) is skipped, not shifted.
- A CF paste of the whole list fills all four boxes. CF copies one column
  per text entity, so a heading can land either side of its column; the
  columns are recognised by content (numbers, `12345-...` part numbers,
  designators, text) with the headings giving the order.

## Tests

```powershell
python -m unittest discover -s tests
```

## Notes

- The app uses global keyboard hooks, so run with permissions that allow keyboard capture.
- FastCAD activation uses a title substring match; adjust the "FastCAD window title contains" field if needed.
- Delay between command text and component entry is currently `0.01` seconds.
- PyAutoGUI failsafe is enabled: move the mouse to the top-left corner quickly to trigger failsafe if needed.
- When launched with `python main.py`, Windows may show the Python icon in the taskbar; launch `dist/FastCADreviewer.exe` to use the app icon.
