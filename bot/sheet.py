"""Read and write the bots' Google Sheet ("Smoklen x Mathy 1910: bot data").

The sheet's Read Me tab sets the rules this module enforces:
  - rows are only added at the bottom, never deleted or reordered;
  - formula columns are never written, not even with an empty value;
  - every write also gets a row in Bot Log.
"""
import datetime
import os
import threading
import time

import gspread
from gspread.utils import ValueRenderOption, rowcol_to_a1

SHEET_ID = os.environ.get("GAME_SHEET_ID", "13OvwlVhfbfPPHnE2ED6-isVc971NcdXxycIMt78QocY")
KEY_FILE = os.environ.get("GOOGLE_SERVICE_ACCOUNT_FILE", "")
REFRESH_SECONDS = int(os.environ.get("SHEET_REFRESH_SECONDS", "60"))
GM_ROLE = os.environ.get("GM_ROLE", "GM")

READ_ONLY_TABS = {"Read Me"}
GM_ONLY_TABS = {"Settings"}
LOG_TAB = "Bot Log"
MAX_SHEET_CHARS = 150000
# Tabs the bots write to but never need to read: Bot Log only grows, so sending
# it on every call would cost more each week. The bots still log every write there.
CONTEXT_SKIP_TABS = {t.strip() for t in os.environ.get(
    "SHEET_CONTEXT_SKIP_TABS", LOG_TAB).split(",") if t.strip()}


class GameSheet:
    def __init__(self):
        self.book = gspread.service_account(filename=KEY_FILE).open_by_key(SHEET_ID)
        self.lock = threading.Lock()
        self.cache_tabs = {}  # tab -> text, in sheet order
        self.cache_time = 0.0
        self.formula_cols = {}  # tab -> set of 1-based column numbers

    # ---------- reading ----------

    def _find_formula_cols(self, ws):
        # A column counts as a formula column if any of its first data rows holds a formula.
        rows = ws.get_values("2:6", value_render_option=ValueRenderOption.formula)
        cols = set()
        for row in rows:
            for i, v in enumerate(row, start=1):
                if isinstance(v, str) and v.startswith("="):
                    cols.add(i)
        return cols

    def as_text(self, force=False, tabs=None):
        """Tabs as tab-separated text, cached for REFRESH_SECONDS.

        tabs: only these tabs (for example the ones just written to). By default
        every tab except CONTEXT_SKIP_TABS."""
        with self.lock:
            if force or time.time() - self.cache_time >= REFRESH_SECONDS:
                self._read_all()
            names = tabs if tabs else [t for t in self.cache_tabs if t not in CONTEXT_SKIP_TABS]
            text = "\n\n".join(self.cache_tabs[t] for t in names if t in self.cache_tabs)
            if len(text) > MAX_SHEET_CHARS:
                text = text[:MAX_SHEET_CHARS] + "\n[...sheet cut off...]"
            return text

    def _read_all(self):
        parts = {}
        for ws in self.book.worksheets():
            if ws.title not in self.formula_cols:
                self.formula_cols[ws.title] = self._find_formula_cols(ws)
            rows = ws.get_all_values()
            formula = self.formula_cols[ws.title]
            lines = []
            for n, r in enumerate(rows, start=1):
                # Skip rows that only hold filled-down formulas; keep real row numbers.
                if not any(v.strip() for i, v in enumerate(r, start=1) if i not in formula):
                    continue
                while r and not r[-1].strip():
                    r = r[:-1]
                lines.append(f"{n}\t" + "\t".join(r))
            head = f"=== Tab: {ws.title} ==="
            if self.formula_cols[ws.title] and ws.title not in READ_ONLY_TABS:
                names = ", ".join(rows[0][c - 1] for c in sorted(self.formula_cols[ws.title])
                                  if rows and c <= len(rows[0]))
                head += f" (formula columns, never written: {names})"
            parts[ws.title] = head + "\n" + "\n".join(lines)
        self.cache_tabs, self.cache_time = parts, time.time()

    # ---------- writing ----------

    def _check_tab(self, tab, is_gm):
        if tab in READ_ONLY_TABS:
            raise ValueError(f"The {tab} tab is read-only.")
        if tab in GM_ONLY_TABS and not is_gm:
            raise ValueError(f"Only the GM can change the {tab} tab.")
        ws = self.book.worksheet(tab)
        if tab not in self.formula_cols:
            self.formula_cols[tab] = self._find_formula_cols(ws)
        return ws

    def _header(self, ws):
        return [h.strip() for h in ws.row_values(1)]

    def _col_for(self, header, name, tab):
        name = name.strip()
        for i, h in enumerate(header, start=1):
            if h.lower() == name.lower():
                return i
        raise ValueError(f"No column '{name}' in {tab}. Columns: {', '.join(header)}")

    def _write_cells(self, ws, row, cells):
        """cells: {col: value}. Writes only those cells, skipping formula columns."""
        data = [{"range": rowcol_to_a1(row, c), "values": [[v]]} for c, v in cells.items()]
        ws.batch_update(data, value_input_option="USER_ENTERED")

    def _next_row(self, ws):
        # First row after the last one with anything in a non-formula column,
        # since formula columns may be filled down the whole tab.
        formula = self.formula_cols.get(ws.title, set())
        last = 1
        for n, r in enumerate(ws.get_all_values(), start=1):
            if any(v.strip() for i, v in enumerate(r, start=1) if i not in formula):
                last = n
        return last + 1

    def _log(self, bot, user, action, tab, row, detail):
        ws = self.book.worksheet(LOG_TAB)
        header = self._header(ws)
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        detail = f"{detail} (asked by {user})"
        # Bot Log columns: Time (UTC), Bot, Tab, Row or ID, Action, Details
        values = {"time (utc)": stamp, "time": stamp, "bot": bot, "tab": tab,
                  "row or id": str(row), "row": str(row), "action": action,
                  "details": detail, "detail": detail}
        if LOG_TAB not in self.formula_cols:
            self.formula_cols[LOG_TAB] = self._find_formula_cols(ws)
        formula = self.formula_cols[LOG_TAB]
        cells = {i: values[h.lower()] for i, h in enumerate(header, start=1)
                 if h.lower() in values and i not in formula}
        if not cells:  # unknown header: write a plain line
            cells = {1: stamp, 2: bot, 3: f"{action} {tab} row {row}: {detail}"}
        self._write_cells(ws, self._next_row(ws), cells)

    def add_row(self, tab, values, bot, user, is_gm):
        with self.lock:
            ws = self._check_tab(tab, is_gm)
            header = self._header(ws)
            formula = self.formula_cols[tab]
            cells, skipped = {}, []
            for name, v in values.items():
                c = self._col_for(header, name, tab)
                if c in formula:
                    skipped.append(name)
                    continue
                cells[c] = "" if v is None else str(v)
            if not cells:
                raise ValueError("Nothing to write.")
            row = self._next_row(ws)
            self._write_cells(ws, row, cells)
            self._log(bot, user, "add row", tab, row,
                      "; ".join(f"{header[c - 1]}={v}" for c, v in cells.items())[:500])
            self.cache_time = 0
        msg = f"Added row {row} to {tab}."
        if skipped:
            msg += f" Left formula columns alone: {', '.join(skipped)}."
        return msg

    def update_cells(self, tab, row, values, bot, user, is_gm):
        with self.lock:
            ws = self._check_tab(tab, is_gm)
            if row < 2:
                raise ValueError("Row 1 is the header and can't be changed.")
            header = self._header(ws)
            formula = self.formula_cols[tab]
            cells = {}
            for name, v in values.items():
                c = self._col_for(header, name, tab)
                if c in formula:
                    raise ValueError(f"'{name}' in {tab} is a formula column and can't be written.")
                cells[c] = "" if v is None else str(v)
            if not cells:
                raise ValueError("Nothing to write.")
            old = ws.row_values(row)
            self._write_cells(ws, row, cells)
            self._log(bot, user, "update", tab, row,
                      "; ".join(f"{header[c - 1]}: {old[c - 1] if c <= len(old) else ''} -> {v}"
                                for c, v in cells.items())[:500])
            self.cache_time = 0
        return f"Updated row {row} of {tab}."


def connect():
    """Returns a GameSheet, or None if no service account key is set up."""
    if not KEY_FILE:
        print("No GOOGLE_SERVICE_ACCOUNT_FILE set: the bots will not use the Google Sheet.", flush=True)
        return None
    try:
        sheet = GameSheet()
        sheet.as_text(force=True)
        print(f"Connected to the Google Sheet {SHEET_ID}.", flush=True)
        return sheet
    except Exception as e:
        print(f"Could not open the Google Sheet: {type(e).__name__}: {e}", flush=True)
        return None


TOOLS = [
    {
        "name": "sheet_add_row",
        "description": (
            "Add one row at the bottom of a tab of the game's Google Sheet. Give values by "
            "column header exactly as the tab shows them. Leave out formula columns; they "
            "fill themselves. The change is logged in Bot Log automatically."),
        "input_schema": {
            "type": "object",
            "properties": {
                "tab": {"type": "string", "description": "Tab name, for example Orders or Nations."},
                "values": {"type": "object", "additionalProperties": {"type": "string"},
                           "description": "Column header -> value."},
            },
            "required": ["tab", "values"],
        },
    },
    {
        "name": "sheet_update_cells",
        "description": (
            "Change cells in an existing row of a tab, for example an order's status or a "
            "design's ruling. Row numbers are the ones shown in the sheet data (row 1 is the "
            "header). Formula columns can't be written. Logged in Bot Log automatically."),
        "input_schema": {
            "type": "object",
            "properties": {
                "tab": {"type": "string"},
                "row": {"type": "integer"},
                "values": {"type": "object", "additionalProperties": {"type": "string"},
                           "description": "Column header -> new value."},
            },
            "required": ["tab", "row", "values"],
        },
    },
]
