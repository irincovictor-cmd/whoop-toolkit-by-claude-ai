import re
from pathlib import Path


def sanitize_filename(name: str) -> str:
    """
    Removes characters that Windows doesn't allow in filenames.
    """
    return re.sub(r'[<>:"/\\|?*]', "", name).strip()


def seconds_to_timestamp(seconds: int) -> str:
    """
    Converts seconds to HH:MM:SS.
    """
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    return f"{hours:02}:{minutes:02}:{secs:02}"


def timestamp_to_seconds(timestamp: str) -> int:
    """
    Converts HH:MM:SS into seconds.
    """
    h, m, s = map(int, timestamp.split(":"))
    return h * 3600 + m * 60 + s


def save_text(path: Path, text: str):
    """
    Saves text to a UTF-8 file.
    """
    with open(path, "w", encoding="utf-8") as file:
        file.write(text)


def load_text(path: Path) -> str:
    """
    Loads UTF-8 text.
    """
    with open(path, "r", encoding="utf-8") as file:
        return file.read()


def ask_yes_no(prompt: str, default: bool = False) -> bool:
    """CLI yes/no prompt. Blank input falls back to `default`."""
    suffix = " [Y/n]: " if default else " [y/N]: "
    answer = input(prompt + suffix).strip().lower()
    if not answer:
        return default
    return answer in ("y", "yes")


def ask_choice(prompt: str, options: list, default_index: int = 0) -> str:
    """
    Prints a numbered list of options and returns the chosen string.
    Blank input picks default_index.
    """
    print(prompt)
    for i, opt in enumerate(options, start=1):
        marker = " (default)" if (i - 1) == default_index else ""
        print(f"  {i}. {opt}{marker}")

    raw = input("> ").strip()
    if not raw:
        return options[default_index]

    try:
        idx = int(raw) - 1
        if 0 <= idx < len(options):
            return options[idx]
    except ValueError:
        pass

    print("Didn't recognize that choice, using default.")
    return options[default_index]