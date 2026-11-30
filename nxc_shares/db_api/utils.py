import pyperclip


def copy_in_clipboard(value: str) -> bool:
    """Copy value to the clipboard, False when no clipboard is available."""
    try:
        pyperclip.copy(value)
    except pyperclip.PyperclipException:
        return False
    return True
