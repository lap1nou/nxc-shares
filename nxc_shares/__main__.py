# PYTHON_ARGCOMPLETE_OK
import sys

import argcomplete

# Only lightweight (stdlib-only) modules are imported at the top level:
# argcomplete re-executes this file on every <TAB>, and every command pays
# for whatever is imported here before doing anything.
from nxc_shares.cli.arguments import parse_arguments
from nxc_shares.cli.constants import BROWSE_SUBCOMMAND, VERSION_SUBCOMMAND


def main():
    parser = parse_arguments()
    # Must run before any heavy import so that shell completion stays instant
    argcomplete.autocomplete(parser)
    args = parser.parse_args()

    # Fast path that needs nothing but the standard library
    if args.command == VERSION_SUBCOMMAND:
        import importlib.metadata

        print(f"nxc-shares v{importlib.metadata.version('nxc-shares')}")
        sys.exit(0)

    from rich.console import Console
    from rich.traceback import install

    # Messages go to stderr: stdout only carries the generated command
    console = Console(soft_wrap=True, stderr=True)
    install(show_locals=False, console=console)

    from nxc_shares.cli.functions import browse_shares
    from nxc_shares.config.config import AppConfig

    try:
        config = AppConfig()

        if args.command == BROWSE_SUBCOMMAND:
            browse_shares(args, config, console)
        else:
            raise NotImplementedError("This function is not available")
    except SystemExit:
        raise
    except Exception:
        console.print_exception(show_locals=False)
        sys.exit(1)


if __name__ == "__main__":
    main()
