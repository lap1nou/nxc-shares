import importlib.metadata
from typing import Any

from textual import on
from textual.app import App, ComposeResult
from textual.theme import Theme
from textual.widgets import DataTable, Footer, Header, Input, Rule

from nxc_shares.config.config import AppConfig
from nxc_shares.tui.widgets.object_datatable import ObjectsDataTable
from nxc_shares.tui.widgets.search_input import SearchInput


class TableApp(App):
    """A read-only searchable table: theme, title, search bar and row
    selection. Subclasses describe the rows and what selecting one does."""

    ICON = "📂"
    COLUMNS: tuple[str, ...] = ()

    def __init__(self, config: AppConfig):
        self.CSS_PATH = "css/general.tcss"
        self.TITLE = f"{self.ICON} nxc-shares v{importlib.metadata.version('nxc-shares')}"
        super().__init__()
        self.config = config
        self.original_data: list[Any] = []
        self._search_index: list[str] = []
        t = config.theme
        self.custom_theme = Theme(
            name="custom",
            primary=t.primary,
            secondary=t.secondary,
            accent=t.accent,
            foreground=t.foreground,
            background=t.background,
            success=t.success,
            warning=t.warning,
            error=t.error,
            surface=t.surface,
            panel=t.panel,
            dark=t.dark,
        )

    # --- layout ---
    def compose(self) -> ComposeResult:
        yield Header()
        yield ObjectsDataTable()
        yield Rule(line_style="heavy")
        yield SearchInput(
            placeholder="🔍 Search... (words are AND-ed, e.g. 'dc01 write:yes proto:smb')",
            id="search-bar",
        )
        yield Footer()

    def on_mount(self) -> None:
        # Subclasses override load_data, not on_mount (Textual calls on_mount
        # on every class of the MRO, the columns would be added twice).
        self.register_theme(self.custom_theme)
        self.theme = "custom"
        self.table.add_columns(*self.COLUMNS)
        self.set_keymap(self.config.keybindings)
        self.query_one(SearchInput).focus()
        self.load_data()

    def load_data(self) -> None:
        """Fill the table once the app is mounted."""

    # --- rows ---
    def row_cells(self, obj) -> tuple:
        """Cells displayed for obj."""
        raise NotImplementedError

    def search_text(self, obj) -> str:
        """Lowercase text matched by the search bar for obj."""
        return "\0".join(map(str, self.row_cells(obj))).lower()

    def is_visible(self, obj) -> bool:
        """Extra filter applied on top of the search (e.g. protocol)."""
        return True

    @property
    def table(self) -> ObjectsDataTable:
        # The main screen, even while a modal is on top.
        return self.screen_stack[0].query_one(ObjectsDataTable)

    def set_rows(self, objects: list) -> None:
        self.original_data = list(objects)
        # Searchable text computed once per refresh, not per keystroke
        self._search_index = [self.search_text(obj) for obj in self.original_data]
        self.refresh_table()

    def refresh_table(self) -> None:
        query = self.screen_stack[0].query_one("#search-bar", Input).value
        terms = query.lower().split()
        self.table.clear()
        self.table.add_keyed_rows(
            (str(index), self.row_cells(obj))
            for index, (obj, haystack) in enumerate(
                zip(self.original_data, self._search_index)
            )
            if self.is_visible(obj) and all(term in haystack for term in terms)
        )

    @on(Input.Changed, "#search-bar")
    def search(self, event: Input.Changed) -> None:
        self.refresh_table()

    # --- selection ---
    def selected_object(self):
        key = self.table.cursor_row_key()
        return None if key is None else self.original_data[int(key)]

    def select_object(self, obj) -> None:
        """Called when Enter is pressed on a row."""

    @on(Input.Submitted, "#search-bar")
    def submit_search(self, event: Input.Submitted) -> None:
        if (obj := self.selected_object()) is not None:
            self.select_object(obj)

    @on(DataTable.RowSelected)
    def row_selected(self, event: DataTable.RowSelected) -> None:
        if (obj := self.selected_object()) is not None:
            self.select_object(obj)
