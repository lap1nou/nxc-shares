# nxc-shares

`nxc-shares` is a **read-only** TUI to browse the SMB and NFS shares discovered by
[NetExec](https://github.com/Pennyw0rth/NetExec) and generate the command to access them.

Its structure follows [Exegol-history](https://github.com/ThePorgs/Exegol-history/tree/dev).

- Reads the `smb.db` and `nfs.db` databases of a NetExec workspace, opened with SQLite's
  read-only mode: nothing is ever added, edited or deleted.
- Table columns: `hostname`, `ip`, `share_name`, `read_access`, `write_access`.
- A share enumerated with several accounts is shown once, with the best access seen.
- Search bar: every word typed must match (hostname, IP, share name, domain). Extra tokens:
  `proto:smb`, `proto:nfs`, `read:yes`, `read:no`, `write:yes`, `write:no`.
  Example: `dc01 write:yes`.
- Pick a program for the selected share and get the command:

| Protocol | Program       | Generated command |
|----------|---------------|-------------------|
| SMB      | `smbclientng` | `smbclientng -d "$DOMAIN" -u "$USER" -p "$PASSWORD" -H 10.0.0.10 -C 'use SYSVOL'` |
| SMB      | `mount`       | `mkdir -p /mnt/smb_10.0.0.10_SYSVOL && mount -t cifs //10.0.0.10/SYSVOL /mnt/smb_10.0.0.10_SYSVOL -o username="$USER",password="$PASSWORD",domain="$DOMAIN"` |
| NFS      | `nxc`         | `nxc nfs 10.0.0.50 --share /home --ls /` |
| NFS      | `mount`       | `mkdir -p /mnt/nfs_10.0.0.50_home && mount -t nfs 10.0.0.50:/home /mnt/nfs_10.0.0.50_home -o nolock` |

Credentials are never read from the NetExec database: commands reference the `$USER`,
`$PASSWORD` and `$DOMAIN` shell variables (the ones set by Exegol-history's `exh set creds`).

> smbclient-ng runs each `-C/--command` at startup and then stays interactive, so
> `-C 'use SHARE'` drops you directly inside the share.

## Install

```bash
pipx install .
# or
uv tool install .
```

## Usage

```bash
nxc-shares browse                 # SMB + NFS shares of the active NetExec workspace
nxc-shares browse smb             # only SMB (F4 switches all / SMB / NFS)
nxc-shares browse nfs -w client1  # another workspace
nxc-shares browse --smb-program mount --nfs-program mount
nxc-shares browse --copy          # also copy the command to the clipboard
nxc-shares version
```

Select a share with **Enter** (or **F1**), choose the program, then:

- **Use**: quit and print the command on stdout,
- **Copy** (`ctrl+y`): copy the command to the clipboard,
- **Cancel** (`escape`): back to the table.

The TUI is drawn on stderr, so the command can be captured or run directly:

```bash
cmd=$(nxc-shares browse smb) && eval "$cmd"
```

### Keybindings

| Key      | Action                                   |
|----------|------------------------------------------|
| `enter`  | Choose a program for the selected share  |
| `f1`     | Same as `enter`                          |
| `f2`     | Copy the IP of the selected share        |
| `f3`     | Copy the share name                      |
| `f4`     | Show all / SMB / NFS shares              |
| `ctrl+c` | Quit                                     |

## Configuration

The configuration is written on first run to `~/.nxc_shares/config.toml`:

```toml
[paths]
nxc_path = "~/.nxc"
# workspace = "default"   # unset: active workspace from ~/.nxc/nxc.conf

[programs]
smb_default = "smbclientng"   # smbclientng | mount
nfs_default = "nxc"           # nxc | mount
smbclientng_binary = "smbclientng"
nxc_binary = "nxc"
mount_base_path = "/mnt"
use_sudo = false

[keybindings]
generate_command = "f1"
copy_ip_clipboard = "f2"
copy_share_clipboard = "f3"
switch_protocol = "f4"
quit = "ctrl+c"

[theme]
inline = true
# primary, secondary, accent, ... same keys as Exegol-history
```

## Project structure

```
nxc_shares/
├── __main__.py            # entrypoint (argcomplete-friendly, lazy imports)
├── cli/                   # argparse arguments, constants, CLI functions
├── config/                # AppConfig + default config.toml
├── db_api/
│   ├── base.py            # Share / Protocol
│   ├── shares.py          # read-only queries on smb.db / nfs.db
│   ├── commands.py        # smbclientng / mount / nxc command generation
│   └── utils.py           # clipboard
└── tui/
    ├── table_app.py       # generic searchable read-only table app
    ├── db_shares.py       # shares app (bindings, actions)
    ├── screens/command_screen.py
    ├── widgets/           # data table, search input
    └── css/general.tcss
```
