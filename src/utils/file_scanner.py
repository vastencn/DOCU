import os
from typing import List, Dict, Any, Optional

def format_size(bytes_size: int) -> str:
    """Formats bytes size into human-readable string."""
    if bytes_size < 1024:
        return f"{bytes_size} B"
    elif bytes_size < 1024 * 1024:
        return f"{bytes_size / 1024:.1f} KB"
    else:
        return f"{bytes_size / (1024 * 1024):.2f} MB"

def scan_directory(
    target_dir: str, 
    include_subfolders: bool = True,
    search_query: str = "",
    extension_filter: str = "All Files (*.*)"
) -> List[Dict[str, Any]]:
    """
    Scans the given target directory and returns metadata for matched files.
    """
    if not os.path.exists(target_dir) or not os.path.isdir(target_dir):
        return []

    results = []
    exclude_dirs = {".git", "__pycache__", "node_modules", ".idea", ".vscode", ".venv", "venv", "backups", "results", "Reports", "templates"}
    
    ext_clean = ""
    if extension_filter and "*." in extension_filter:
        parts = extension_filter.split("*.")
        if len(parts) > 1:
            raw_ext = parts[1].split(")")[0].strip().lower()
            if raw_ext != "*":
                ext_clean = f".{raw_ext}"

    search_tokens = [t.strip().lower() for t in search_query.split(",") if t.strip()] if search_query else []

    def _walk_entries(current_path: str):
        try:
            with os.scandir(current_path) as entries:
                for entry in entries:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            if entry.name not in exclude_dirs:
                                yield from _walk_entries(entry.path)
                        elif entry.is_file(follow_symlinks=False):
                            yield entry
                    except OSError:
                        continue
        except OSError:
            pass

    if include_subfolders:
        entry_iter = _walk_entries(target_dir)
    else:
        def _flat_entries(current_path: str):
            try:
                with os.scandir(current_path) as entries:
                    for entry in entries:
                        try:
                            if entry.is_file(follow_symlinks=False):
                                yield entry
                        except OSError:
                            continue
            except OSError:
                pass
        entry_iter = _flat_entries(target_dir)

    for entry in entry_iter:
        ext = os.path.splitext(entry.name)[1].lower()
        if ext_clean and ext != ext_clean:
            continue

        rel_path = os.path.relpath(entry.path, target_dir)
        if search_tokens:
            name_lower = entry.name.lower()
            rel_lower = rel_path.lower()
            if not any(token in name_lower or token in rel_lower for token in search_tokens):
                continue

        try:
            size = entry.stat().st_size
        except OSError:
            size = 0

        results.append({
            "name": entry.name,
            "rel_path": rel_path,
            "full_path": entry.path,
            "size": size,
            "size_str": format_size(size),
            "ext": ext
        })

    results.sort(key=lambda x: x["rel_path"].lower())
    return results

def read_file_preview(file_path: str, max_lines: Optional[int] = None) -> str:
    """
    Reads lines of a file for preview.
    If max_lines is None or <= 0, reads the entire file content.
    """
    if not os.path.exists(file_path) or not os.path.isfile(file_path):
        return "[Error: File not found]"
    
    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            if max_lines is None or max_lines <= 0:
                content = f.read()
            else:
                lines = []
                for _ in range(max_lines):
                    line = f.readline()
                    if not line:
                        break
                    lines.append(line)
                content = "".join(lines)
            
            if not content:
                return "[Empty File]"
            return content
    except Exception as e:
        return f"[Unable to read file: {e}]"

def read_entire_file(file_path: str) -> str:
    """Reads and returns the complete text content of a file."""
    return read_file_preview(file_path, max_lines=None)

