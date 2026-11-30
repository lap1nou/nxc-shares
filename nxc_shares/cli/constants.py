# Lightweight module: must only import the standard library.
# It is imported on every invocation (including shell tab-completion),
# so keeping it free of textual / sqlalchemy keeps startup fast.

BROWSE_SUBCOMMAND = "browse"
VERSION_SUBCOMMAND = "version"

PROTOCOL_ALL = "all"
PROTOCOL_SMB = "smb"
PROTOCOL_NFS = "nfs"
PROTOCOL_CHOICES = (PROTOCOL_ALL, PROTOCOL_SMB, PROTOCOL_NFS)

PROGRAM_SMBCLIENTNG = "smbclientng"
PROGRAM_MOUNT = "mount"
PROGRAM_NXC = "nxc"
