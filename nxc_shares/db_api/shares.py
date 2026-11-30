"""Read-only access to the shares stored in the NetExec workspace databases.

The databases are always opened with SQLite's ``mode=ro``: this module only
reads, it never adds, edits or deletes anything.
"""

import ipaddress
from pathlib import Path
from urllib.parse import quote

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from nxc_shares.db_api.base import Protocol, Share

SMB_DB_FILENAME = "smb.db"
NFS_DB_FILENAME = "nfs.db"

# A share is stored once per user that enumerated it (hostid, userid, name):
# rows are merged per host and share, keeping the best access seen.
# Older NetExec versions store hosts.id in shares.hostid, newer ones store the
# hostname, so both are joined.
SMB_SHARES_QUERY = text(
    """
    SELECT
        h.hostname          AS hostname,
        h.ip                AS ip,
        h.domain            AS domain,
        s.hostid            AS raw_host,
        s.name              AS share_name,
        MAX(COALESCE(s.read, 0))  AS read_access,
        MAX(COALESCE(s.write, 0)) AS write_access
    FROM shares s
    LEFT JOIN hosts h
        ON h.id = s.hostid
        OR (typeof(s.hostid) = 'text'
            AND (lower(h.hostname) = lower(s.hostid) OR h.ip = s.hostid))
    GROUP BY COALESCE(h.id, s.hostid), s.name
    """
)

# NFS shares reference their host by the target given to nxc (IP or name)
NFS_SHARES_QUERY = text(
    """
    SELECT
        h.hostname          AS hostname,
        h.ip                AS ip,
        ''                  AS domain,
        s.host              AS raw_host,
        s.share             AS share_name,
        MAX(COALESCE(s.read_perm, 0))  AS read_access,
        MAX(COALESCE(s.write_perm, 0)) AS write_access
    FROM shares s
    LEFT JOIN hosts h
        ON h.ip = s.host OR lower(h.hostname) = lower(s.host)
    GROUP BY COALESCE(h.id, s.host), s.share
    """
)

QUERIES = {
    Protocol.SMB: (SMB_DB_FILENAME, SMB_SHARES_QUERY),
    Protocol.NFS: (NFS_DB_FILENAME, NFS_SHARES_QUERY),
}


class SharesReadError(Exception):
    """A NetExec database exists but its shares could not be read."""


def open_readonly(db_path: Path) -> Engine:
    """SQLAlchemy engine on db_path that SQLite refuses to write to."""
    uri_path = quote(str(Path(db_path).resolve()))
    return create_engine(f"sqlite:///file:{uri_path}?mode=ro&uri=true")


def _is_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return False
    return True


def _row_to_share(protocol: Protocol, row) -> Share:
    raw_host = "" if row.raw_host is None else str(row.raw_host)
    hostname = row.hostname or ""
    ip = row.ip or ""

    # Host not found in the hosts table: use what the share row references
    if not ip and _is_ip(raw_host):
        ip = raw_host
    if not hostname and raw_host and not _is_ip(raw_host) and not raw_host.isdigit():
        hostname = raw_host

    return Share(
        protocol=protocol,
        hostname=hostname,
        ip=ip,
        share_name=row.share_name or "",
        read_access=bool(row.read_access),
        write_access=bool(row.write_access),
        domain=row.domain or "",
    )


def get_shares(workspace_path: Path, protocol: Protocol) -> list[Share]:
    """Shares of one protocol, an empty list when its database does not exist."""
    db_filename, query = QUERIES[protocol]
    db_path = Path(workspace_path) / db_filename
    if not db_path.is_file():
        return []

    engine = open_readonly(db_path)
    try:
        with engine.connect() as connection:
            rows = connection.execute(query).all()
    except SQLAlchemyError as e:
        raise SharesReadError(f"Could not read the shares from {db_path}: {e}") from e
    finally:
        engine.dispose()

    return [_row_to_share(protocol, row) for row in rows]


def get_all_shares(
    workspace_path: Path, protocols: tuple[Protocol, ...] = tuple(Protocol)
) -> tuple[list[Share], list[str]]:
    """Shares of every requested protocol, sorted, and the read errors met."""
    shares, errors = [], []
    for protocol in protocols:
        try:
            shares.extend(get_shares(workspace_path, protocol))
        except SharesReadError as e:
            errors.append(str(e))

    shares.sort(
        key=lambda s: (
            tuple(Protocol).index(s.protocol),
            _ip_sort_key(s.ip),
            s.hostname.lower(),
            s.share_name.lower(),
        )
    )
    return shares, errors


def _ip_sort_key(ip: str) -> tuple:
    try:
        address = ipaddress.ip_address(ip)
        return (0, address.version, int(address))
    except ValueError:
        return (1, 0, 0)
