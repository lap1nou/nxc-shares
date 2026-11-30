"""Generation of the commands used to access a share.

Credentials are never taken from the NetExec database: the commands reference
the ``$USER``, ``$PASSWORD`` and ``$DOMAIN`` shell variables (the ones set by
Exegol-history), which the shell expands when the command is run.
"""

import ipaddress
import re
import shlex
from enum import StrEnum

from nxc_shares.config.config import ConfigPrograms
from nxc_shares.db_api.base import Protocol, Share

USER_VARIABLE = '"$USER"'
PASSWORD_VARIABLE = '"$PASSWORD"'
DOMAIN_VARIABLE = '"$DOMAIN"'


class Program(StrEnum):
    SMBCLIENTNG = "smbclientng"
    MOUNT = "mount"
    NXC = "nxc"


PROGRAMS: dict[Protocol, tuple[Program, ...]] = {
    Protocol.SMB: (Program.SMBCLIENTNG, Program.MOUNT),
    Protocol.NFS: (Program.NXC, Program.MOUNT),
}


def default_program(protocol: Protocol, programs: ConfigPrograms) -> Program:
    wanted = programs.smb_default if protocol == Protocol.SMB else programs.nfs_default
    available = PROGRAMS[protocol]
    return Program(wanted) if wanted in available else available[0]


def build_command(share: Share, program: Program, programs: ConfigPrograms) -> str:
    builders = {
        (Protocol.SMB, Program.SMBCLIENTNG): _smb_smbclientng,
        (Protocol.SMB, Program.MOUNT): _smb_mount,
        (Protocol.NFS, Program.NXC): _nfs_nxc,
        (Protocol.NFS, Program.MOUNT): _nfs_mount,
    }
    try:
        builder = builders[(share.protocol, program)]
    except KeyError:
        raise ValueError(
            f"{program} can't be used for {share.protocol.upper()} shares"
        ) from None
    return builder(share, programs)


# --- SMB ---
def _smb_smbclientng(share: Share, programs: ConfigPrograms) -> str:
    # smbclient-ng runs each -C/--command at startup (split with shlex), then
    # stays interactive: "use SHARE" drops the user directly inside the share.
    startup_command = f"use {_smbclientng_argument(share.share_name)}"
    return " ".join(
        (
            shlex.quote(programs.smbclientng_binary),
            f"-d {DOMAIN_VARIABLE}",
            f"-u {USER_VARIABLE}",
            f"-p {PASSWORD_VARIABLE}",
            f"-H {shlex.quote(share.target)}",
            f"-C {shlex.quote(startup_command)}",
        )
    )


def _smbclientng_argument(value: str) -> str:
    """Quote value for smbclient-ng's own shlex parsing, only when needed
    (keeps "use C$" readable instead of a pile of nested quotes)."""
    if re.fullmatch(r"[^\s'\"\\]+", value):
        return value
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _smb_mount(share: Share, programs: ConfigPrograms) -> str:
    mount_point = _mount_point(Protocol.SMB, share, programs)
    unc_path = f"//{_host_for_path(share.target)}/{share.share_name}"
    options = (
        f"username={USER_VARIABLE},password={PASSWORD_VARIABLE},domain={DOMAIN_VARIABLE}"
    )
    return _with_mkdir(
        mount_point,
        f"mount -t cifs {shlex.quote(unc_path)} {shlex.quote(mount_point)} -o {options}",
        programs,
    )


# --- NFS ---
def _nfs_nxc(share: Share, programs: ConfigPrograms) -> str:
    return " ".join(
        (
            shlex.quote(programs.nxc_binary),
            "nfs",
            shlex.quote(share.target),
            f"--share {shlex.quote(share.share_name)}",
            "--ls /",
        )
    )


def _nfs_mount(share: Share, programs: ConfigPrograms) -> str:
    mount_point = _mount_point(Protocol.NFS, share, programs)
    export = f"{_host_for_path(share.target)}:{share.share_name}"
    return _with_mkdir(
        mount_point,
        f"mount -t nfs {shlex.quote(export)} {shlex.quote(mount_point)} -o nolock",
        programs,
    )


# --- helpers ---
def _host_for_path(target: str) -> str:
    """IPv6 addresses must be bracketed inside //host/share and host:/export."""
    try:
        if ipaddress.ip_address(target).version == 6:
            return f"[{target}]"
    except ValueError:
        pass
    return target


def _mount_point(protocol: Protocol, share: Share, programs: ConfigPrograms) -> str:
    name = f"{protocol}_{share.target}_{share.share_name}"
    name = re.sub(r"[^A-Za-z0-9.-]+", "_", name).strip("_")
    return f"{programs.mount_base_path.rstrip('/')}/{name}"


def _with_mkdir(mount_point: str, mount_command: str, programs: ConfigPrograms) -> str:
    sudo = "sudo " if programs.use_sudo else ""
    return f"{sudo}mkdir -p {shlex.quote(mount_point)} && {sudo}{mount_command}"
