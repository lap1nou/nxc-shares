from dataclasses import dataclass
from enum import StrEnum


class Protocol(StrEnum):
    SMB = "smb"
    NFS = "nfs"


@dataclass(frozen=True)
class Share:
    """A share as stored by NetExec, merged across the users that accessed it."""

    protocol: Protocol
    hostname: str
    ip: str
    share_name: str
    read_access: bool
    write_access: bool
    domain: str = ""

    @property
    def target(self) -> str:
        """Address used in the generated commands: the IP, else the hostname."""
        return self.ip or self.hostname

    def search_text(self) -> str:
        """Lowercase text matched by the search bar.

        Besides the visible columns, it holds ``proto:``, ``read:`` and
        ``write:`` tokens so a search such as ``proto:smb write:yes`` works.
        """
        yes_no = {True: "yes", False: "no"}
        return " ".join(
            (
                self.hostname,
                self.ip,
                self.share_name,
                self.domain,
                f"proto:{self.protocol}",
                f"read:{yes_no[self.read_access]}",
                f"write:{yes_no[self.write_access]}",
            )
        ).lower()
