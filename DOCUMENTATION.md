# DOCU Project Documentation

This document maps the structure, architecture, and responsibilities of the files in the `DOCU` documentation and workspace system.

## Project Overview
DOCU is a lightweight, modern, code-driven documentation tool and file browser built on Python 3 and CustomTkinter. It provides a Windows 11 native aesthetic, folder browsing, dynamic file checklist management, instant file inspection/previewing, and multi-file code aggregation reports with selective inclusion and recursive exploration.

## Directory Structure

```text
E:\DOCU\
├── .gitignore               # Comprehensive Git ignore rules (Python, IDE, OS, Reports)
├── AGENT.md                 # System Directive & Standard Operating Procedure (SOP)
├── DOCUMENTATION.md         # Map of project architecture and module responsibilities
├── CHANGELOG.md             # Chronological ledger of versions and modifications
├── README.md                # Repository overview, installation, and usage documentation
├── requirements.txt         # Pinned Python package dependencies
├── pyproject.toml           # Standard Python package and build configuration
├── docu_backup.py           # Verification and backup automation script
├── verify_milestone.py      # Automated verification runner (v0.01)
├── verify_milestone_v02.py  # Automated verification runner (v0.02)
├── verify_milestone_v04.py  # Automated verification runner (v0.04)
├── verify_milestone_v05.py  # Automated verification runner (v0.05)
├── verify_milestone_v06.py  # Automated verification runner (v0.06)
├── verify_milestone_v07.py  # Automated verification runner (v0.07)
├── verify_milestone_v08.py  # Automated verification runner (v0.08)
├── verify_milestone_v09.py  # Automated verification runner (v0.09)
├── verify_milestone_v10.py  # Automated verification runner (v0.10)
├── verify_milestone_v11.py  # Automated verification runner (v0.11)
├── verify_milestone_v12.py  # Automated verification runner (v0.12)
├── verify_milestone_v13.py  # Automated verification runner (v0.13)
├── main.py                  # Application entry point
├── run.bat                  # One-click Windows batch launcher
├── package.json             # Workspace metadata and configuration
├── backups/                 # Validated ZIP archives generated per milestone (ignored by git)
├── Reports/                 # Generated aggregate documentation text reports (ignored by git)
├── results/                 # Verification outputs and test logs (ignored by git)
│   ├── v0.01/
│   │   └── operational_log.txt
│   ├── v0.02/
│   │   └── operational_log.txt
│   ├── v0.03/
│   │   └── operational_log.txt
│   ├── v0.04/
│   │   └── operational_log.txt
│   ├── v0.05/
│   │   └── operational_log.txt
│   ├── v0.06/
│   │   └── operational_log.txt
│   ├── v0.07/
│   │   └── operational_log.txt
│   ├── v0.08/
│   │   └── operational_log.txt
│   ├── v0.09/
│   │   └── operational_log.txt
│   ├── v0.10/
│   │   └── operational_log.txt
│   ├── v0.11/
│   │   └── operational_log.txt
│   ├── v0.12/
│   │   └── operational_log.txt
│   └── v0.13/
│       └── operational_log.txt
└── src/
    ├── ui/
    │   ├── __init__.py      # UI package initializer
    │   ├── app.py           # CustomTkinter modern UI implementation (FileBrowserApp)
    │   └── aggregate_modal.py # Full-featured aggregate modal dialog (interactive checklist & folder switcher)
    └── utils/
        ├── __init__.py      # Utilities package initializer
        ├── file_scanner.py  # File system scanner, metadata extractor, and file preview loader
        └── aggregator.py    # Recursive aggregation engine with tree mapping, selective filtering & line numbering
```

## Module Responsibilities

### `main.py`
- Main execution entry point.
- Bootstraps the CustomTkinter runtime, resolves initial working directory, and launches `FileBrowserApp`.

### `src/ui/app.py` (`FileBrowserApp`)
- Encapsulates the desktop graphical interface using `customtkinter`.
- **Header Panel:**
  - Directory path input and `filedialog.askdirectory()` browser.
  - "Create Aggregate" button directly adjacent to the folder path for fast report generation.
  - File extension combo filter (`*.md`, `*.py`, `*.json`, `*.txt`, etc.).
  - Filename search filter with live key-up event handling.
  - Subfolder recursion toggle.
  - Theme mode toggling (Dark / Light).
- **Checklist Panel (`CTkScrollableFrame`):**
  - Dynamically renders `CTkCheckBox` components for scanned files.
  - Provides bulk selection helpers: `Select All`, `Deselect All`, `Invert Selection`.
  - Integrates file size preview badges with direct preview hooks.
- **Preview & Inspection Panel:**
  - Text area (`CTkTextbox`) for inspecting code, documentation, and generated aggregate reports.
- **Status Bar:**
  - Real-time tally of selected files versus total scanned files.

### `src/ui/aggregate_modal.py` (`AggregateModal`)
- Comprehensive modal interface dedicated to preparing and generating aggregate reports:
  - **In-Dialog Folder Browser:** Displays the active folder and allows browsing/switching to a different target folder directly within the modal.
  - **Include Recursive Toggle:** Controls recursive scanning (checked by default). Changing the toggle automatically refreshes the candidate list.
  - **File Type Filter:** Radio selector for `All`, `JS`, `JSON`, and `Custom` extension filtering.
  - **Collapsible Hierarchical Folder Tree ("Files to Aggregate"):**
    - Organizes candidate files into a hierarchical directory tree with folder expand/collapse toggle buttons (`▼` / `▶`).
    - Every folder row includes a folder checkbox displaying the folder name and total file count (`📁 folder_name/ (N files)`).
    - Unchecking or checking a folder checkbox automatically selects or unselects all descendant files and subfolders, whether the folder is collapsed or expanded.
    - Expanding a folder ("break it open") exposes individual file checkboxes with file sizes, allowing granular selection and exclusion of specific files.
    - Ancestor folder checkboxes dynamically synchronize based on child states (`_update_ancestors`), automatically reflecting partial or complete child selections.
  - **Tree Action Controls:** `Collapse` (collapse all folders), `Expand` (expand all folders), `All` (select all), `None` (deselect all), and `Invert` selection shortcuts.
  - **Right-Hand Inspection & Status Panel:** Displays instant readiness summary without expensive tree pre-computations, and displays the full compiled aggregate report upon generation.
  - **Status & Output Controls:** Direct "Create Aggregate" trigger with dynamic file count badge and one-click "Open Reports" button.

### `src/utils/aggregator.py`
- **`generate_tree_map()`**: Converts a list of relative file paths into a clean ASCII tree representation at the top of the aggregate report.
- **`collect_files_for_aggregation()`**: Scans directories with support for recursive or top-level scanning (`recursive: bool`), filtering by extension ('JS' strictly matches only `.js` files, 'JSON', 'All', or user-defined custom extensions) and ignoring cache/build artifacts.
- **`create_aggregate_file()`**: Compiles all target or pre-selected files (`selected_files: List[Dict]`) into a single unified report formatted with:
  - Header report metadata and recursion status.
  - Hierarchical tree map reflecting included files.
  - File comment headers (`// FILE:`, `// PATH:`, `// FULL PATH:`).
  - Explicit line numbering on every line in `<line_number>::<line_content>` format.
  - Automatically saved to `E:\DOCU\Reports\`.

### `src/utils/file_scanner.py`
- **`scan_directory()`**: Recursively or flatly scans directories, filtering out ignored folders (`.git`, `__pycache__`, `backups`, `results`, `Reports`).
- **`format_size()`**: Formats raw byte counts into human-readable strings (B, KB, MB).
- **`read_file_preview()`**: Safely extracts lines of text and code files for instant UI display.

### `docu_backup.py`
- Validates source files against size limits and allowed extensions.
- Creates timestamped ZIP archives in `backups/`.
- Verifies archive integrity with `testzip()` and checks for blacklisted directories.

## Cache-Free Aggregation & Zero-Preload Architecture
The DOCU aggregation engine maintains zero in-memory caching and zero preloading of file contents:
- **Zero Preload on Scans**: `scan_directory()` and `collect_files_for_aggregation()` collect strictly lightweight metadata (`name`, `rel_path`, `full_path`, `ext`, `size`, `size_str`) using recursive `os.scandir` generators without reading any file contents.
- **On-Demand Processing**: Files are opened and processed strictly when `Create Aggregate` or `🔄 Regenerate` is clicked.
- **Direct Stream I/O**: `create_aggregate_file()` opens each file individually with context managers (`with open(...) as src:`), streams formatted lines into the output file, and closes each file immediately.
- **Clean Disposal**: Transient strings, tree maps, and selection lists are explicitly deleted (`del ...`) followed by immediate `gc.collect()` invocations, keeping the application memory footprint minimal (~2.0 MB).
- **High-Performance UI & Render Capping**: Candidate lists in both `FileBrowserApp` and `AggregateModal` cap active checkbox widgets to `MAX_WIDGETS = 500`, displaying a limit banner when directories exceed 500 files. This balances immediate multi-file visibility and selection with preventing canvas geometry recalculation overhead from overwhelming the Python GUI thread during continuous window `<Configure>` drag and resize events.
- **2 Hz (500ms) Debounced Rate-Limiting**: All dynamic directory rescans and search filter operations are throttled to a maximum frequency of twice per second (500ms), eliminating GUI thread locking during rapid keystroke entry.

## Verification Protocol
All milestones are validated with automated verification scripts that log operational results:
- `verify_milestone_v13.py`: Validates `MAX_WIDGETS = 500` render expansion, displaying full checkbox sets up to 500 files, capping at 500 for > 500 files with dynamic overflow notices, search filtering, and clean destruction (`results/v0.13/operational_log.txt`).
- `verify_milestone_v12.py`: Validates `MAX_WIDGETS = 150` render capping, limit notices, 2 Hz (500ms) debounced rate-limiting across rapid bursts, live search filtering in app and modal, and clean destruction (`results/v0.12/operational_log.txt`).
- `verify_milestone_v11.py`: Validates collapsible folder tree, single & global collapse/expand toggles, collapsed folder selection/deselection, expanded individual file selection ("break it open"), ancestor state propagation, and selective aggregation execution (`results/v0.11/operational_log.txt`).
- `verify_milestone_v10.py`: Validates zero preload on scans/initialization, instant selection actions, on-demand compilation, and minimal memory footprint (`results/v0.10/operational_log.txt`).
- `verify_milestone_v09.py`: Validates exclusive `.js` filtering, rejecting `.mjs`, `.cjs`, `.jsx`, `.json`, etc. across collection engine and GUI modal (`results/v0.09/operational_log.txt`).
- `verify_milestone_v08.py`: Validates 4-cycle real-time disk mutation and cache-free regeneration (`results/v0.08/operational_log.txt`).
- `verify_milestone_v07.py`: Validates live in-place `🔄 Regenerate` button transformation and disk rescan (`results/v0.07/operational_log.txt`).
- `verify_milestone_v06.py`: Validates complete file loading without truncation and clipboard copying (`results/v0.06/operational_log.txt`).
- `verify_milestone_v05.py`: Validates `run.bat` launcher and pre-flight Python verification (`results/v0.05/operational_log.txt`).
- `verify_milestone_v04.py`: Validates aggregate modal folder switching and selective file filtering (`results/v0.04/operational_log.txt`).

