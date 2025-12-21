"""Sheet helpers: find 'Name' headers and extract 3x4 move blocks.

This module provides safe wrappers around gspread read calls to help
stay under Sheets API read quotas. Configuration via environment:
- `SHEETS_READ_LIMIT` (default 100) — conservative reads per minute
- `SHEETS_MIN_INTERVAL` (default 0.5s) — min seconds between read calls
- `SHEETS_WINDOW_SECONDS` (default 60) — window length in seconds
"""

import os
import time
import random
from gspread.exceptions import APIError


# Configurable conservative thresholds (override with env vars)
READ_LIMIT = int(os.getenv("SHEETS_READ_LIMIT", "100"))
MIN_INTERVAL = float(os.getenv("SHEETS_MIN_INTERVAL", "0.5"))
WINDOW_SECONDS = int(os.getenv("SHEETS_WINDOW_SECONDS", "60"))


list_of_moves = []

# Windowed counters and timestamps
_read_count = 0
_read_window_start = time.time()
_last_call_time = 0.0


def _sleep_if_needed():
    """Ensure we stay under READ_LIMIT per WINDOW_SECONDS and enforce MIN_INTERVAL.

    If the current window is exhausted, sleep until the next window. Also ensure a
    minimum interval between calls to spread requests.
    """
    global _read_count, _read_window_start, _last_call_time
    now = time.time()
    # reset window if elapsed
    if now - _read_window_start >= WINDOW_SECONDS:
        _read_window_start = now
        _read_count = 0

    if _read_count >= READ_LIMIT:
        # sleep until window ends
        sleep_for = WINDOW_SECONDS - (now - _read_window_start)
        if sleep_for > 0:
            time.sleep(sleep_for)
        _read_window_start = time.time()
        _read_count = 0

    # enforce minimum interval between calls
    elapsed = now - _last_call_time
    if elapsed < MIN_INTERVAL:
        time.sleep(MIN_INTERVAL - elapsed)


def _safe_call(fn, *args, **kwargs):
    """Call `fn(*args, **kwargs)` with quota-safety and 429 retry.

    Uses exponential backoff with jitter on 429 and retries, then re-raises.
    Also updates window counters and `last_call` timestamp.
    """
    global _read_count, _read_window_start, _last_call_time
    max_attempts = 6
    attempt = 0
    base_delay = 1.0
    while True:
        _sleep_if_needed()
        try:
            result = fn(*args, **kwargs)
            _read_count += 1
            _last_call_time = time.time()
            return result
        except APIError as e:
            msg = str(e)
            if '429' in msg or 'Quota exceeded' in msg:
                attempt += 1
                if attempt >= max_attempts:
                    raise
                # exponential backoff with full jitter
                delay = base_delay * (2 ** (attempt - 1))
                jitter = random.uniform(0, delay * 0.5)
                sleep_for = delay + jitter
                # reset window before sleeping to avoid immediate re-trigger
                _read_count = 0
                _read_window_start = time.time()
                _last_call_time = 0.0
                time.sleep(sleep_for)
                continue
            raise


def col_to_letter(col: int) -> str:
    letters = ''
    while col > 0:
        col, rem = divmod(col - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


def a1_to_rowcol(a1: str) -> tuple:
    letters = ''
    numbers = ''
    for ch in a1:
        if ch.isalpha():
            letters += ch.upper()
        elif ch.isdigit():
            numbers += ch
    col = 0
    for ch in letters:
        col = col * 26 + (ord(ch) - 64)
    row = int(numbers) if numbers else None
    return row, col


def find_all_names_a1(sheet, col: int = 1, max_rows: int | None = None, start_row: int = 1) -> list:
    """Find all cells containing the exact string 'Name' in a single column.

    Returns A1 addresses like ['A1', 'A12']. Uses one `col_values` call.
    Args:
        sheet: gspread Spreadsheet object.
        col: 1-based column index (default 1 -> column A).
        max_rows: optionally limit how many rows to scan from start_row.
        start_row: starting row (1-based) to scan from.
    """
    col_vals = _safe_call(sheet.sheet1.col_values, col)
    
    # Apply offset to start_row
    if start_row > 1:
        col_vals = col_vals[start_row - 1:]
    
    if max_rows is not None:
        col_vals = col_vals[:max_rows]

    col_letter = col_to_letter(col)
    a1_list: list[str] = []
    for idx, val in enumerate(col_vals, start=start_row):
        if val == 'Name':
            a1_list.append(f"{col_letter}{idx}")
    return a1_list


def find_all_names_cells(sheet, col: int = 1, max_rows: int | None = None) -> list:
    """Compatibility wrapper for older name: returns list of A1 addresses.

    Older code imports `find_all_names_cells`; keep compatibility by delegating
    to `find_all_names_a1`.
    """
    return find_all_names_a1(sheet, col=col, max_rows=max_rows)


def _parse_sheet_and_cell(cell_ref: str) -> tuple:
    """Parse 'SheetName!A1' or just 'A1' into (sheet_name, a1_address).
    
    Returns (sheet_name, a1_address) where sheet_name is None if not specified.
    """
    if '!' in cell_ref:
        sheet_name, a1_addr = cell_ref.rsplit('!', 1)
        # Remove quotes if present (e.g., 'pokemov py' -> pokemov py)
        if sheet_name.startswith("'") and sheet_name.endswith("'"):
            sheet_name = sheet_name[1:-1]
        return sheet_name, a1_addr
    return None, cell_ref


def get_move_block_vals(sheet, start_cell=None, start_cell_a1: str | None = None) -> tuple:
    """Return values for a move block starting from a header cell.

    Reads a 3x4 rectangle below/at the `start_cell` and returns a tuple:
    (move_name, move_type, move_tier, move_class, move_effect)
    
    start_cell can be:
    - A string like 'A1' or 'SheetName!A1'
    - A tuple (row, col) or (row, col, sheet_name)
    - An object with .row, .col attributes
    """
    worksheet = sheet.sheet1  # default worksheet
    
    if start_cell is None:
        if start_cell_a1:
            sheet_name, a1_addr = _parse_sheet_and_cell(start_cell_a1)
            if sheet_name:
                worksheet = sheet.worksheet(sheet_name)
            start_row, start_col = a1_to_rowcol(a1_addr)
        else:
            a1s = find_all_names_a1(sheet, col=1)
            if not a1s:
                raise ValueError("Cannot determine start cell: no 'Name' header found and no start supplied")
            start_row, start_col = a1_to_rowcol(a1s[0])
    else:
        if isinstance(start_cell, str):
            sheet_name, a1_addr = _parse_sheet_and_cell(start_cell)
            if sheet_name:
                worksheet = sheet.worksheet(sheet_name)
            start_row, start_col = a1_to_rowcol(a1_addr)
        elif isinstance(start_cell, tuple):
            if len(start_cell) == 3:
                start_row, start_col, sheet_name = start_cell
                worksheet = sheet.worksheet(sheet_name)
            elif len(start_cell) == 2:
                start_row, start_col = start_cell
            else:
                raise ValueError(f"Invalid tuple: {start_cell}")
        else:
            start_row = start_cell.row
            start_col = start_cell.col

    cells = _safe_call(worksheet.range, start_row + 1, start_col, start_row + 3, start_col + 3)

    def _val(r: int, c: int):
        idx = r * 4 + c
        if idx < len(cells):
            return cells[idx].value
        return None

    move_name = _val(0, 0)
    move_type = _val(0, 1)
    move_tier = _val(0, 2)
    move_class = _val(0, 3)
    move_effect = _val(2, 0)

    return move_name, move_type, move_tier, move_class, move_effect


def get_row_vals(sheet):
    return _safe_call(sheet.sheet1.row_values, 1)


def make_newtab(sheet, tab_name: str):
    sheet.add_worksheet(title=tab_name, rows="100", cols="20")
    return tab_name


def headers(cellrange: str, sheet):
    return _safe_call(sheet.sheet1.get, cellrange)


def get_all_move_blocks(sheet, names_cells: list | None = None) -> list:
    """Get move blocks for all 'Name' cells using `batch_get` where possible.

    Returns a list of tuples (move_name, move_type, move_tier, move_class, move_effect).
    """
    if names_cells is None:
        names_cells = find_all_names_a1(sheet, col=1)

    ranges: list[str] = []
    for item in names_cells:
        if isinstance(item, str):
            start_row, start_col = a1_to_rowcol(item)
        elif isinstance(item, tuple) and len(item) == 2:
            start_row, start_col = item
        else:
            start_row, start_col = item.row, item.col
        r1 = start_row + 1
        c1 = start_col
        r2 = start_row + 3
        c2 = start_col + 3
        ranges.append(f"{col_to_letter(c1)}{r1}:{col_to_letter(c2)}{r2}")

    try:
        client = getattr(sheet, 'client', None)
        # spreadsheet id attribute may be 'id' or 'spreadsheet_id'
        spreadsheet_id = getattr(sheet, 'id', None) or getattr(sheet, 'spreadsheet_id', None)
        if client and spreadsheet_id:
            results = _safe_call(client.batch_get, spreadsheet_id, ranges)
        else:
            # fallback if passed a Worksheet or other object
            results = _safe_call(sheet.batch_get, ranges)
    except Exception:
        move_blocks = [get_move_block_vals(sheet, start_cell=item) for item in names_cells]
        list_of_moves.clear()
        list_of_moves.extend(move_blocks)
        return move_blocks

    move_blocks: list[tuple] = []
    for block_values in results:
        matrix = [[None] * 4 for _ in range(3)]
        for r_idx, row in enumerate(block_values):
            if r_idx >= 3:
                break
            for c_idx, val in enumerate(row):
                if c_idx >= 4:
                    break
                matrix[r_idx][c_idx] = val
        move_blocks.append((matrix[0][0], matrix[0][1], matrix[0][2], matrix[0][3], matrix[2][0]))

    list_of_moves.clear()
    list_of_moves.extend(move_blocks)
    return move_blocks


def move_move_blocks_to_newtab(sheet, tab_name: str):
    make_newtab(sheet, tab_name)
    return get_all_move_blocks(sheet)
