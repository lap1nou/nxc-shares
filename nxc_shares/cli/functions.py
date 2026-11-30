import sys
from pathlib import Path

from rich.console import Console

from nxc_shares.cli.constants import PROTOCOL_ALL
from nxc_shares.config.config import AppConfig
from nxc_shares.db_api.base import Protocol
from nxc_shares.db_api.commands import Program
from nxc_shares.db_api.utils import copy_in_clipboard


def browse_shares(args, config: AppConfig, console: Console) -> None:
    """Open the TUI, then print the generated command (if any) on stdout.

    Textual draws on stderr, so ``cmd=$(nxc-shares browse)`` captures only
    the command.
    """
    from nxc_shares.tui.db_shares import DbSharesApp

    if args.nxc_path:
        config.paths.nxc_path = Path(args.nxc_path).expanduser()
    if args.workspace:
        config.paths.workspace = args.workspace

    workspace_path = config.paths.workspace_path()
    if not workspace_path.is_dir():
        console.print(
            f"[-] NetExec workspace not found: {workspace_path}", markup=False
        )
        sys.exit(1)

    programs = {}
    if args.smb_program:
        programs[Protocol.SMB] = Program(args.smb_program)
    if args.nfs_program:
        programs[Protocol.NFS] = Program(args.nfs_program)

    protocol = None if args.protocol == PROTOCOL_ALL else Protocol(args.protocol)

    app = DbSharesApp(config, workspace_path, protocol, programs)
    command = app.run(inline=config.theme.inline)

    if not command:
        return

    print(command)
    if args.copy and not copy_in_clipboard(command):
        console.print("[-] No clipboard available", markup=False)
