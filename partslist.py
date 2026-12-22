"""partslist.py — Read a whole PARTS LIST copied out of FastCAD with CF.

CF (the "copy for Excel" XP) puts the selected text on the clipboard as
tab separated text: ONE COLUMN PER TEXT ENTITY, ordered left to right by
the entity's origin, one row per line inside the entity. A FastCAD parts
list is one multi-line entity per column (ITEM, QTY, US PART NUMBER,
DESCRIPTION, TYPICAL MANUF & P/N, USAGE) plus a one-line entity per
heading, so the block holds the heading columns AND the data columns,
interleaved in an order that depends on fractions of an inch.

So the columns are sorted out by what is in them:

  * a column with one cell that reads like a heading is a heading - it
    only says which ORDER the roles come in (DESCRIPTION before MANUF...)
  * whole numbers                      -> ITEM / QTY (ITEM counts 1, 2, 3...)
  * 12345-xxxx                         -> US PART NUMBER
  * reference designators (C1, R2-R9)  -> USAGE
  * any other text                     -> DESCRIPTION / TYPICAL MANUF

A list long enough to be split into two blocks (two columns of the same
kind) is joined block by block. Pure functions, no Tk.
"""

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from designators import designator_share

ROLES = ("item", "qty", "pn", "desc", "manuf", "usage")

_INT_RE = re.compile(r"^\d+(\.\d+)?$")
_NOTE_RE = re.compile(r"^(SEE|FOR|REF)\b", re.IGNORECASE)
_PN_RE = re.compile(r"^#?\d{4,6}-[A-Z0-9][A-Z0-9-]*$", re.IGNORECASE)


@dataclass
class PartRow:
    item: str = ""
    qty: str = ""
    pn: str = ""
    desc: str = ""
    manuf: str = ""
    usage: str = ""


@dataclass
class PartsList:
    rows: List[PartRow] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


def looks_like_cf_block(text: str) -> bool:
    """A paste with tabs in it is a CF block (several columns at once)."""
    return "\t" in (text or "")


def heading_role(text: str) -> Optional[str]:
    """The role a parts-list heading names, or None if it is not one."""
    t = re.sub(r"\s+", " ", (text or "").strip().upper())
    if not t or len(t) > 30:
        return None
    if "USAGE" in t or t in ("REF DES", "REFERENCE", "REFERENCE DESIGNATOR"):
        return "usage"
    if "MANUF" in t or "MFR" in t or "MFG" in t:
        return "manuf"
    if t.startswith("DESC"):
        return "desc"
    if t in ("QTY", "QTY.", "QUANTITY", "QTY/ASSY"):
        return "qty"
    if "PART NUMBER" in t or "PART NO" in t or t in ("P/N", "PN", "USPN"):
        return "pn"
    if t in ("ITEM", "ITEM NO", "ITEM NO.", "FIND NO", "NO", "NO."):
        return "item"
    return None


def _kind(values: List[str]) -> str:
    """int / pn / usage / text, from the non-blank cells of one column."""
    cells = [v.strip() for v in values if v.strip()]
    if not cells:
        return "empty"
    n = len(cells)
    if sum(1 for c in cells if _INT_RE.match(c)) >= 0.8 * n:
        return "int"
    if sum(1 for c in cells if _PN_RE.match(c)) >= 0.6 * n:
        return "pn"
    # "SEE VIEW." / "FOR REF" rows are usage notes, not evidence either way.
    noted = [c for c in cells if not _NOTE_RE.match(c)]
    if noted and sum(1 for c in noted if designator_share(c) >= 0.5) >= 0.6 * len(noted):
        return "usage"
    return "text"


def _counts_up(values: List[str]) -> bool:
    """1, 2, 3 ... (or 34, 35, 36 ... in a second block): an ITEM column."""
    cells = [v.strip() for v in values if v.strip()]
    if len(cells) < 2 or not all(c.isdigit() for c in cells):
        return False
    first = int(cells[0])
    return all(int(c) == first + i for i, c in enumerate(cells))


def _trimmed(values: List[str]) -> List[str]:
    out = list(values)
    while out and not out[-1].strip():
        out.pop()
    return out


def _order(found: List[str], allowed: tuple, default: tuple) -> tuple:
    """The order `allowed` roles appear in among the headings, else default."""
    seen = []
    for r in found:
        if r in allowed and r not in seen:
            seen.append(r)
    for r in default:
        if r not in seen:
            seen.append(r)
    return tuple(seen)


def _split_blocks(kinds: List[tuple]) -> List[List[tuple]]:
    """A list too long for one block repeats its columns further right.
    A new block starts when the first column's kind comes round again
    after other kinds have been seen."""
    blocks: List[List[tuple]] = []
    cur: List[tuple] = []
    first = kinds[0][1]
    for col, kind in kinds:
        if cur and kind == first and any(k != first for _c, k in cur):
            blocks.append(cur)
            cur = []
        cur.append((col, kind))
    blocks.append(cur)
    return blocks


def _assign(block: List[tuple], headings: List[str]) -> Dict[str, List[str]]:
    """Role -> column, for one block."""
    out: Dict[str, List[str]] = {}
    of = {k: [c for c, kk in block if kk == k] for k in ("int", "pn", "usage", "text")}
    if of["pn"]:
        out["pn"] = of["pn"][0]
    if of["usage"]:
        out["usage"] = of["usage"][0]

    # Whole numbers: ITEM and QTY. Headings say the order; without them a
    # column counting up by one is ITEM and the other one QTY.
    ints = of["int"]
    if any(r in headings for r in ("item", "qty")):
        if len(ints) == 1:
            out["qty" if "qty" in headings else "item"] = ints[0]
        else:
            order = _order(headings, ("item", "qty"), ("item", "qty"))
            for role, col in zip(order, ints):
                out[role] = col
    elif len(ints) >= 2:
        item = next((c for c in ints if _counts_up(c)), ints[0])
        out["item"] = item
        out["qty"] = next(c for c in ints if c is not item)
    elif ints:
        long_count = _counts_up(ints[0]) and len(_trimmed(ints[0])) >= 5
        out["item" if long_count else "qty"] = ints[0]

    # Text: DESCRIPTION then TYPICAL MANUF unless the headings say otherwise.
    texts = of["text"]
    if len(texts) == 1 and "desc" not in headings and "manuf" in headings:
        out["manuf"] = texts[0]
    else:
        order = _order(headings, ("desc", "manuf"), ("desc", "manuf"))
        for role, col in zip(order, texts):
            out[role] = col
    return out


def parse_cf_block(text: str) -> PartsList:
    """Turn a CF clipboard block of a parts list into rows."""
    result = PartsList()
    lines = (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        result.warnings.append("The clipboard is empty.")
        return result

    grid = [ln.split("\t") for ln in lines]
    ncols = max(len(r) for r in grid)
    columns = [[r[j] if j < len(r) else "" for r in grid] for j in range(ncols)]

    headings: List[str] = []          # roles, in the order they appear
    data: List[List[str]] = []        # data columns, in order
    for col in columns:
        cells = [c for c in col if c.strip()]
        if not cells:
            continue
        role = heading_role(cells[0])
        if len(cells) == 1 and role:
            headings.append(role)
            continue
        if role and len(cells) > 1 and col[0].strip() == cells[0]:
            # A heading typed into the column's own entity: it is row 0 of
            # this column only, so it comes off before the rows line up.
            headings.append(role)
            col = col[1:]
        data.append(col)

    # A one-cell column that is not a heading (the PARTS LIST title, a
    # stray note) is noise when the real columns have several rows.
    longest = max((len([c for c in col if c.strip()]) for col in data), default=0)
    if longest > 1:
        data = [col for col in data if len([c for c in col if c.strip()]) > 1]
    kinds = [(col, _kind(col)) for col in data]
    kinds = [(c, k) for c, k in kinds if k != "empty"]
    if not kinds:
        result.warnings.append("No parts-list columns found in the clipboard.")
        return result

    blocks = [_assign(b, headings) for b in _split_blocks(kinds)]
    if not any("usage" in b for b in blocks):
        result.warnings.append("No USAGE column found (C1, R2-R9 ...).")

    # Join block by block: each block is as long as its longest column
    # (CF drops a column's trailing blank lines, so a part with no usage
    # at the bottom of a block would otherwise pull the rest up).
    joined: Dict[str, List[str]] = {r: [] for r in ROLES}
    for b in blocks:
        length = max((len(_trimmed(c)) for c in b.values()), default=0)
        for role in ROLES:
            part = list(b.get(role, []))[:length]
            joined[role].extend(part + [""] * (length - len(part)))

    # Every part has a QTY and a DESCRIPTION, so those two must agree.
    # (USAGE and MANUF can be blank on the last row and come up short.)
    for i, b in enumerate(blocks, 1):
        lengths = {r: len(_trimmed(b[r])) for r in ("qty", "desc") if r in b}
        if len(set(lengths.values())) > 1:
            detail = ", ".join(f"{r.upper()} {n}" for r, n in lengths.items())
            where = f" in block {i}" if len(blocks) > 1 else ""
            result.warnings.append(f"Columns have different row counts{where} "
                                   f"({detail}) - check the rows line up.")

    for i in range(len(joined["usage"])):
        row = PartRow(**{r: joined[r][i].strip() for r in ROLES})
        if any(getattr(row, r) for r in ("qty", "pn", "desc", "manuf", "usage")):
            result.rows.append(row)
    return result


def after_colon(text: str) -> str:
    """'Murata Electronics: GRM21BR60J107ME15L' -> 'GRM21BR60J107ME15L'."""
    text = (text or "").strip()
    pos = text.find(":")
    return text[pos + 1:].strip() if pos != -1 else text
