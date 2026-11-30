from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Label, RadioButton, RadioSet, Static, TextArea

from nxc_shares.config.config import ConfigPrograms
from nxc_shares.db_api.base import Protocol, Share
from nxc_shares.db_api.commands import PROGRAMS, Program, build_command
from nxc_shares.db_api.utils import copy_in_clipboard


def access_text(allowed: bool) -> Text:
    return Text("yes", style="bold green") if allowed else Text("no", style="bold red")


class CommandScreen(ModalScreen[str | None]):
    """Choose a program for the share and get the command to access it.

    Dismissed with the command when the user picks "Use", None otherwise.
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel"),
        Binding("ctrl+y", "copy", "Copy command"),
    ]

    def __init__(self, share: Share, programs: ConfigPrograms, program: Program):
        super().__init__()
        self.share = share
        self.programs = programs
        self.available_programs = PROGRAMS[share.protocol]
        self.program = program if program in self.available_programs else self.available_programs[0]

    def compose(self) -> ComposeResult:
        share = self.share
        location = (
            f"//{share.target}/{share.share_name}"
            if share.protocol == Protocol.SMB
            else f"{share.target}:{share.share_name}"
        )
        summary = Text.assemble(
            (f"{share.protocol.upper()} ", "bold"),
            (location, "bold"),
            f"  ({share.hostname})" if share.hostname else "",
            "\nread: ",
            access_text(share.read_access),
            "  write: ",
            access_text(share.write_access),
        )

        with Container() as container:
            container.border_title = "Access share"
            yield Static(summary, id="share_summary")
            yield Label("Program")
            with RadioSet(id="program_radioset"):
                for program in self.available_programs:
                    yield RadioButton(str(program), value=program == self.program)
            yield Label("Command")
            yield TextArea(
                self.command(),
                read_only=True,
                soft_wrap=True,
                show_line_numbers=False,
                id="command_preview",
            )
            with Horizontal(id="actions_horizontal"):
                yield Button("Use", variant="primary", id="use_button")
                yield Button("Copy", variant="success", id="copy_button")
                yield Button("Cancel", variant="error", id="cancel_button")

    def on_mount(self) -> None:
        self.query_one(RadioSet).focus()

    def command(self) -> str:
        return build_command(self.share, self.program, self.programs)

    @on(RadioSet.Changed, "#program_radioset")
    def program_changed(self, event: RadioSet.Changed) -> None:
        self.program = self.available_programs[event.index]
        self.query_one("#command_preview", TextArea).load_text(self.command())

    @on(Button.Pressed, "#use_button")
    def use(self) -> None:
        self.dismiss(self.command())

    @on(Button.Pressed, "#copy_button")
    def action_copy(self) -> None:
        if copy_in_clipboard(self.command()):
            self.notify("Command copied to the clipboard")
        else:
            self.notify("No clipboard available", severity="error")

    @on(Button.Pressed, "#cancel_button")
    def action_cancel(self) -> None:
        self.dismiss(None)
