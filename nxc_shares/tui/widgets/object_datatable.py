from collections.abc import Iterable

from rich.text import Text
from textual.coordinate import Coordinate
from textual.widgets import DataTable
from textual.widgets._data_table import CellType, RowDoesNotExist, RowKey


class _PlainCell(Text):
    """A cell displayed as literal text.

    DataTable renders str cells as Rich markup, so a share named
    "Backup[/]2024" would crash the table and "[link=...]" would be
    interpreted. Values come from the NetExec database (i.e. from remote
    hosts), so they are stored as Text, which DataTable renders literally.
    """


def _to_cell(value: CellType) -> CellType:
    if isinstance(value, str):
        return _PlainCell(value)
    return value


class ObjectsDataTable(DataTable):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.zebra_stripes = True
        self.cursor_type = "row"

    def add_row(self, *cells: CellType, **kwargs) -> RowKey:
        return super().add_row(*(_to_cell(cell) for cell in cells), **kwargs)

    def add_keyed_rows(self, rows: Iterable[tuple[str, tuple]]) -> None:
        for key, cells in rows:
            self.add_row(*cells, key=key)

    def cursor_row_key(self) -> str | None:
        """Key of the row under the cursor, None when the table is empty."""
        if self.row_count == 0:
            return None
        try:
            cell_key = self.coordinate_to_cell_key(Coordinate(self.cursor_row, 0))
        except RowDoesNotExist:
            return None
        return cell_key.row_key.value
