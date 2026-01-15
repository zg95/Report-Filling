from __future__ import annotations

from copy import copy
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Iterable, Optional

import openpyxl
from openpyxl.cell.cell import Cell


@dataclass(frozen=True)
class DailyRow:
    date: str
    unit: str
    content: str
    count: str


def _copy_cell_style(src: Cell, dst: Cell) -> None:
    """
    Copy style from one cell to another safely.

    On some openpyxl versions, direct assignment of StyleProxy objects can raise:
    TypeError: unhashable type: 'StyleProxy'
    So we copy() the style components.
    """
    dst._style = copy(src._style)
    dst.number_format = src.number_format
    dst.alignment = copy(src.alignment)
    dst.font = copy(src.font)
    dst.fill = copy(src.fill)
    dst.border = copy(src.border)
    dst.protection = copy(src.protection)


def _copy_row_style(ws, src_row_idx: int, dst_row_idx: int, min_col: int, max_col: int) -> None:
    # Row height
    ws.row_dimensions[dst_row_idx].height = ws.row_dimensions[src_row_idx].height
    # Cells
    for col in range(min_col, max_col + 1):
        src = ws.cell(row=src_row_idx, column=col)
        dst = ws.cell(row=dst_row_idx, column=col)
        _copy_cell_style(src, dst)


def _clear_values(ws, start_row: int, end_row: int, start_col: int, end_col: int) -> None:
    for r in range(start_row, end_row + 1):
        for c in range(start_col, end_col + 1):
            ws.cell(row=r, column=c).value = None


def generate_xlsx(template_path: Path, title: str, rows: Iterable[DailyRow]) -> BytesIO:
    """
    Fill the provided template workbook and return the generated xlsx in-memory.

    Template assumptions (based on your current `工作日报.xlsx`):
    - Title is merged A1:D1
    - Header row at 2
    - Data starts at row 3 with 4 columns (A-D):
      A=date, B=unit/分类(可选), C=content, D=count/页数
    """
    wb = openpyxl.load_workbook(template_path)
    ws = wb.active

    # Update title (A1:D1 merged)
    ws["A1"].value = title

    data_start_row = 3
    min_col = 1
    max_col = 4

    template_last_row = ws.max_row
    if template_last_row < data_start_row:
        template_last_row = data_start_row

    # Clear existing values in the template data area
    _clear_values(ws, data_start_row, template_last_row, min_col, max_col)

    rows_list = list(rows)

    # Ensure enough rows exist (insert if needed), copying style from the last template data row
    needed_last_row = data_start_row + len(rows_list) - 1
    if needed_last_row > template_last_row:
        style_src_row = max(template_last_row, data_start_row)
        for r in range(template_last_row + 1, needed_last_row + 1):
            ws.insert_rows(r)
            _copy_row_style(ws, style_src_row, r, min_col=min_col, max_col=max_col)

    # Write data rows
    for idx, item in enumerate(rows_list):
        r = data_start_row + idx
        ws.cell(row=r, column=1).value = item.date
        ws.cell(row=r, column=2).value = item.unit
        ws.cell(row=r, column=3).value = item.content
        ws.cell(row=r, column=4).value = item.count or None

    out = BytesIO()
    wb.save(out)
    return out


