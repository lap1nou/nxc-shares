import configparser
import tomllib
from pathlib import Path

from nxc_shares.config.utils import write_file

DEFAULT_KEYBINDS = {
    "generate_command": "f1",
    "copy_ip_clipboard": "f2",
    "copy_share_clipboard": "f3",
    "switch_protocol": "f4",
    "quit": "ctrl+c",
}


class AppConfig:
    NXC_SHARES_HOME_FOLDER_NAME = Path.home() / ".nxc_shares"
    CONFIG_FILENAME = "config.toml"

    def __init__(
        self, config_path: Path = NXC_SHARES_HOME_FOLDER_NAME / CONFIG_FILENAME
    ):
        write_file(config_path, "nxc_shares.config", AppConfig.CONFIG_FILENAME)
        with open(config_path, "rb") as config_file:
            config_data = tomllib.load(config_file)

        self.paths = ConfigPaths(**config_data.get("paths", {}))
        self.programs = ConfigPrograms(**config_data.get("programs", {}))
        # Missing keys fall back to the defaults so old config files keep working
        self.keybindings = DEFAULT_KEYBINDS | config_data.get("keybindings", {})
        self.theme = ConfigTheme(**config_data.get("theme", {}))


class ConfigPaths:
    NXC_CONF_FILENAME = "nxc.conf"
    WORKSPACES_FOLDER_NAME = "workspaces"

    def __init__(self, nxc_path: str = "~/.nxc", workspace: str | None = None):
        self.nxc_path = Path(nxc_path).expanduser()
        self.workspace = workspace

    def active_workspace(self) -> str:
        """Workspace from the config, else the one currently selected in nxc.conf."""
        if self.workspace:
            return self.workspace

        parser = configparser.ConfigParser()
        try:
            parser.read(self.nxc_path / self.NXC_CONF_FILENAME)
        except configparser.Error:
            return "default"
        return parser.get("nxc", "workspace", fallback="default") or "default"

    def workspace_path(self) -> Path:
        return self.nxc_path / self.WORKSPACES_FOLDER_NAME / self.active_workspace()


class ConfigPrograms:
    def __init__(
        self,
        smb_default: str = "smbclientng",
        nfs_default: str = "nxc",
        smbclientng_binary: str = "smbclientng",
        nxc_binary: str = "nxc",
        mount_base_path: str = "/mnt",
        use_sudo: bool = False,
    ):
        self.smb_default = smb_default
        self.nfs_default = nfs_default
        self.smbclientng_binary = smbclientng_binary
        self.nxc_binary = nxc_binary
        self.mount_base_path = mount_base_path
        self.use_sudo = use_sudo


class ConfigTheme:
    def __init__(
        self,
        primary: str = "#0178D4",
        secondary: str = "#004578",
        accent: str = "#ffa62b",
        foreground: str = "#e0e0e0",
        background: str = None,
        success: str = "#4EBF71",
        warning: str = "#ffa62b",
        error: str = "#ba3c5b",
        surface: str = None,
        panel: str = None,
        dark: bool = True,
        clipboard_icon: str = "📋",
        command_icon: str = "🚀",
        switch_icon: str = "🔀",
        inline: bool = True,
    ):
        self.primary = primary
        self.secondary = secondary
        self.accent = accent
        self.foreground = foreground
        self.background = background
        self.success = success
        self.warning = warning
        self.error = error
        self.surface = surface
        self.panel = panel
        self.dark = dark
        self.clipboard_icon = clipboard_icon
        self.command_icon = command_icon
        self.switch_icon = switch_icon
        self.inline = inline
