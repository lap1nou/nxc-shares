from pathlib import Path

from textual.app import SystemCommand
from textual.binding import Binding
from textual.keys import Keys
from textual.screen import Screen

from nxc_shares.config.config import AppConfig
from nxc_shares.db_api.base import Protocol, Share
from nxc_shares.db_api.commands import Program, default_program
from nxc_shares.db_api.shares import get_all_shares
from nxc_shares.db_api.utils import copy_in_clipboard
from nxc_shares.tui.screens.command_screen import CommandScreen, access_text
from nxc_shares.tui.table_app import TableApp

# None means "all protocols"
PROTOCOL_CYCLE: tuple[Protocol | None, ...] = (None, Protocol.SMB, Protocol.NFS)


def _build_bindings() -> list[Binding]:
    # Textual reads BINDINGS before __init__, so they come from the default
    # config; the user's keymap is applied in on_mount (set_keymap).
    icons = AppConfig().theme
    return [
        Binding(
            Keys.F1,
            "generate_command",
            f"{icons.command_icon} Command",
            id="generate_command",
            tooltip="Choose a program and generate the command for the selected share",
        ),
        Binding(
            Keys.F2,
            "copy_ip",
            f"{icons.clipboard_icon} IP",
            id="copy_ip_clipboard",
            tooltip="Copy the IP of the selected share",
        ),
        Binding(
            Keys.F3,
            "copy_share",
            f"{icons.clipboard_icon} Share",
            id="copy_share_clipboard",
            tooltip="Copy the name of the selected share",
        ),
        Binding(
            Keys.F4,
            "switch_protocol",
            f"{icons.switch_icon} Protocol",
            id="switch_protocol",
            tooltip="Show all / SMB / NFS shares",
        ),
        Binding(Keys.ControlC, "quit", "Quit", id="quit", show=False, priority=True),
    ]


class DbSharesApp(TableApp):
    """Read-only browser of the SMB / NFS shares of a NetExec workspace.

    Exits with the generated command, or None when the user quits.
    """

    ICON = "📂"
    COLUMNS = ("hostname", "ip", "share_name", "read_access", "write_access")
    BINDINGS = _build_bindings()

    def __init__(
        self,
        config: AppConfig,
        workspace_path: Path,
        protocol: Protocol | None = None,
        programs: dict[Protocol, Program] | None = None,
    ):
        super().__init__(config)
        self.workspace_path = Path(workspace_path)
        self.protocol = protocol
        self.programs = programs or {}
        self.last_program: dict[Protocol, Program] = {}

    # --- data ---
    def load_data(self) -> None:
        shares, errors = get_all_shares(self.workspace_path)
        for error in errors:
            self.notify(error, severity="error", markup=False, timeout=10)
        self.set_rows(shares)
        self.update_sub_title()
        if not shares and not errors:
            self.notify(
                f"No SMB / NFS share found in {self.workspace_path}",
                severity="warning",
                markup=False,
                timeout=10,
            )

    def row_cells(self, share: Share) -> tuple:
        return (
            share.hostname,
            share.ip,
            share.share_name,
            access_text(share.read_access),
            access_text(share.write_access),
        )

    def search_text(self, share: Share) -> str:
        return share.search_text()

    def is_visible(self, share: Share) -> bool:
        return self.protocol is None or share.protocol == self.protocol

    def update_sub_title(self) -> None:
        shown = self.protocol.upper() if self.protocol else "SMB + NFS"
        count = sum(1 for share in self.original_data if self.is_visible(share))
        self.sub_title = f"workspace: {self.workspace_path.name} | {shown} | {count} shares"

    # --- actions ---
    def select_object(self, share: Share) -> None:
        program = self.last_program.get(share.protocol) or self.programs.get(
            share.protocol
        ) or default_program(share.protocol, self.config.programs)

        screen = CommandScreen(share, self.config.programs, program)

        def on_dismiss(command: str | None) -> None:
            # Preselect the same program for the next share of this protocol
            self.last_program[share.protocol] = screen.program
            if command:
                self.exit(command)

        self.push_screen(screen, on_dismiss)

    def action_generate_command(self) -> None:
        if (share := self.selected_object()) is not None:
            self.select_object(share)

    def action_copy_ip(self) -> None:
        if (share := self.selected_object()) is not None:
            self._copy(share.target, "IP")

    def action_copy_share(self) -> None:
        if (share := self.selected_object()) is not None:
            self._copy(share.share_name, "Share name")

    def _copy(self, value: str, label: str) -> None:
        if copy_in_clipboard(value):
            self.notify(f"{label} copied to the clipboard", markup=False)
        else:
            self.notify("No clipboard available", severity="error")

    def action_switch_protocol(self) -> None:
        index = PROTOCOL_CYCLE.index(self.protocol)
        self.protocol = PROTOCOL_CYCLE[(index + 1) % len(PROTOCOL_CYCLE)]
        self.refresh_table()
        self.update_sub_title()

    def get_system_commands(self, screen: Screen):
        yield from super().get_system_commands(screen)
        yield SystemCommand(
            "Generate command",
            "Choose a program and generate the command for the selected share",
            self.action_generate_command,
        )
        yield SystemCommand("Copy IP", "Copy the IP of the selected share", self.action_copy_ip)
        yield SystemCommand(
            "Copy share", "Copy the name of the selected share", self.action_copy_share
        )
        yield SystemCommand(
            "Switch protocol", "Show all / SMB / NFS shares", self.action_switch_protocol
        )
