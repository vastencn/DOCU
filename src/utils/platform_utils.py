import os
import sys
import shutil
import subprocess
from pathlib import Path
from typing import Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_MINDSCAPE_REL = Path("FLOW-ER") / "packages" / "mindscape" / "raw_mindscape"
LEGACY_WINDOWS_DEFAULT_DIR = r"E:\FLOW-ER\packages\mindscape\raw_mindscape"


def get_project_root() -> str:
    """Returns the absolute path to the DOCU repository root."""
    return str(PROJECT_ROOT)


def get_reports_dir() -> str:
    """Returns the default Reports output directory inside the DOCU root."""
    return str(PROJECT_ROOT / "Reports")


def get_templates_dir() -> str:
    """Returns the default templates directory inside the DOCU root."""
    return str(PROJECT_ROOT / "templates")


def get_default_source_dir() -> str:
    """
    Resolves the default source directory across operating systems.
    Priority:
      1. DOCU_DEFAULT_DIR environment variable (if it exists)
      2. FLOW-ER/packages/mindscape/raw_mindscape (sibling/workspace/home/Windows lookup)
      3. Current working directory (if accessible)
      4. DOCU project root directory
    """
    env_dir = os.environ.get("DOCU_DEFAULT_DIR", "").strip()
    if env_dir and os.path.isdir(env_dir):
        return os.path.abspath(env_dir)

    candidate_dirs = []
    for parent in PROJECT_ROOT.parents[:3]:
        candidate_dirs.append(parent / RAW_MINDSCAPE_REL)
    candidate_dirs.append(Path.home() / "Desktop" / "projects" / RAW_MINDSCAPE_REL)
    if sys.platform == "win32":
        candidate_dirs.append(Path(LEGACY_WINDOWS_DEFAULT_DIR))

    for candidate in candidate_dirs:
        if candidate.is_dir():
            return str(candidate.resolve())

    try:
        cwd = os.getcwd()
        if os.path.isdir(cwd):
            return os.path.abspath(cwd)
    except OSError:
        pass

    return str(PROJECT_ROOT)


def open_in_file_manager(path: str) -> None:
    """Opens a folder or file in the native OS file manager."""
    abs_path = os.path.abspath(path)
    if not os.path.exists(abs_path):
        raise FileNotFoundError(f"Path does not exist: {abs_path}")

    if sys.platform == "win32":
        os.startfile(abs_path)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", abs_path], start_new_session=True)
    else:
        opener = shutil.which("xdg-open") or shutil.which("gio")
        if not opener:
            raise RuntimeError("No file manager opener found (expected 'xdg-open' or 'gio').")
        cmd = [opener, "open", abs_path] if os.path.basename(opener) == "gio" else [opener, abs_path]
        subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )


def get_ui_font() -> Tuple[str, int]:
    """Returns a clean platform-appropriate UI font tuple for ttk widgets."""
    if sys.platform == "win32":
        return ("Segoe UI", 10)
    if sys.platform == "darwin":
        return ("SF Pro Text", 12)
    return ("DejaVu Sans", 10)


def get_mono_font_family() -> str:
    """Returns a platform-appropriate monospace font family name."""
    if sys.platform == "win32":
        return "Consolas"
    if sys.platform == "darwin":
        return "Menlo"
    return "DejaVu Sans Mono"


def normalize_path_key(path: str) -> str:
    """Normalizes a filesystem path for dictionary/set comparison using OS case rules."""
    return os.path.normcase(os.path.normpath(path))


def normalize_rel_path(rel_path: str) -> str:
    """Converts relative path separators to portable POSIX forward slashes."""
    return rel_path.replace("\\", "/")


def normalize_rel_key(rel_path: str) -> str:
    """Normalizes a relative path for cross-platform template comparison."""
    portable = normalize_rel_path(rel_path)
    return portable.lower() if sys.platform == "win32" else portable


def copy_to_clipboard(widget, text: str) -> None:
    """
    Copies text to the system clipboard.
    Always populates the Tk clipboard; on Linux also mirrors to wl-copy / xclip / xsel
    when available so clipboard contents persist after the Tk window closes.
    """
    widget.clipboard_clear()
    widget.clipboard_append(text)
    widget.update_idletasks()

    if not sys.platform.startswith("linux"):
        return

    cmd = None
    if os.environ.get("WAYLAND_DISPLAY") and shutil.which("wl-copy"):
        cmd = ["wl-copy"]
    elif shutil.which("xclip"):
        cmd = ["xclip", "-selection", "clipboard"]
    elif shutil.which("xsel"):
        cmd = ["xsel", "--clipboard", "--input"]

    if cmd:
        try:
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            if proc.stdin is not None:
                proc.stdin.write(text.encode("utf-8"))
                proc.stdin.close()
        except Exception:
            pass
