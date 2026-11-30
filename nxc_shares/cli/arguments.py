import argparse

from nxc_shares.cli.constants import (
    BROWSE_SUBCOMMAND,
    PROGRAM_MOUNT,
    PROGRAM_NXC,
    PROGRAM_SMBCLIENTNG,
    PROTOCOL_ALL,
    PROTOCOL_CHOICES,
    VERSION_SUBCOMMAND,
)


def parse_arguments() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nxc-shares",
        description="""
            nxc-shares: browse (read-only) the SMB and NFS shares stored in the
            NetExec database and generate the command to access them.
        """,
    )

    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser(
        VERSION_SUBCOMMAND,
        help="Display nxc-shares current version.",
    )

    browse_subparser(subparsers)

    return parser


def browse_subparser(subparsers):
    browse_parser = subparsers.add_parser(
        BROWSE_SUBCOMMAND,
        help="Browse the SMB / NFS shares of a NetExec workspace in the TUI.",
    )
    browse_parser.add_argument(
        "protocol",
        nargs="?",
        choices=PROTOCOL_CHOICES,
        default=PROTOCOL_ALL,
        help="Protocol of the shares to display (default: %(default)s).",
    )
    browse_parser.add_argument(
        "-w",
        "--workspace",
        help="NetExec workspace to read (default: the active workspace from nxc.conf).",
    )
    browse_parser.add_argument(
        "--nxc-path",
        help="NetExec home folder (default: the value from the configuration file, ~/.nxc).",
    )
    browse_parser.add_argument(
        "--smb-program",
        choices=(PROGRAM_SMBCLIENTNG, PROGRAM_MOUNT),
        help="Program preselected for SMB shares.",
    )
    browse_parser.add_argument(
        "--nfs-program",
        choices=(PROGRAM_NXC, PROGRAM_MOUNT),
        help="Program preselected for NFS shares.",
    )
    browse_parser.add_argument(
        "-c",
        "--copy",
        action="store_true",
        help="Also copy the generated command to the clipboard.",
    )
