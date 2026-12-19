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
├── verify_milestone_v14.py  # Automated verification runner (v0.14)
├── verify_milestone_v15.py  # Automated verification runner (v0.15)
├── verify_milestone_v16.py  # Automated verification runner (v0.16)
├── verify_milestone_v17.py  # Automated verification runner (v0.17)
├── verify_milestone_v18.py  # Automated verification runner (v0.18)
├── verify_milestone_v19.py  # Automated verification runner (v0.19)
├── verify_milestone_v20.py  # Automated verification runner (v0.20)
├── main.py                  # Application entry point (launches DocuApp root)
├── run.bat                  # One-click Windows batch launcher
├── run.sh                   # Cross-platform Linux/macOS shell launcher
├── package.json             # Workspace metadata and configuration
├── templates/               # Saved folder & file selection templates (*.json)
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
│   ├── v0.13/
│   │   └── operational_log.txt
│   ├── v0.14/
│   │   └── operational_log.txt
│   ├── v0.15/
│   │   └── operational_log.txt
│   ├── v0.16/
│   │   └── operational_log.txt
│   ├── v0.17/
│   │   └── operational_log.txt
│   ├── v0.18/
│   │   └── operational_log.txt
│   ├── v0.19/
│   │   └── operational_log.txt
│   └── v0.20/
│       └── operational_log.txt
└── src/
    ├── ui/
    │   ├── __init__.py      # UI package initializer
    │   └── app.py           # Consolidated root application window (DocuApp with ttk.Treeview)
    └── utils/
        ├── __init__.py      # Utilities package initializer
        ├── platform_utils.py # Cross-platform paths, file manager opener, fonts, clipboard & path normalization
        ├── file_scanner.py  # File system scanner, metadata extractor, and file preview loader
        └── aggregator.py    # Recursive aggregation engine with tree mapping, selective filtering & line numbering
```

## Module Responsibilities

### `main.py`
- Main execution entry point.
- Bootstraps the CustomTkinter runtime, resolves initial working directory via `get_default_source_dir()` (or CLI argument override), and launches `DocuApp` as the primary root window.

### `src/utils/platform_utils.py`
- Centralizes all OS-specific behavior so DOCU runs from a single codebase on Linux, Windows, and macOS:
  - Dynamic resolution of project root, `Reports/`, `templates/`, and default source folder (`DOCU_DEFAULT_DIR` env var, legacy Windows path when present, or current directory).
  - Cross-platform file manager launching (`os.startfile`, `xdg-open`/`gio`, `open`).
  - Platform UI and monospace font defaults, `os.path.normcase` path normalization, and Linux clipboard persistence helpers.

### `src/ui/app.py` (`DocuApp`)
- Consolidated, high-performance desktop application window inheriting directly from `ctk.CTk`.
- Initializes with `target_dir` resolved dynamically via `get_default_source_dir()`, `output_dir` via `get_reports_dir()`, and `templates_dir` via `get_templates_dir()`.
- **Top Controls:**
  - Source folder path input and `filedialog.askdirectory()` browser.
  - "Rescan" button for immediate disk synchronization.
  - Subfolder recursion toggle (`Include Recursive`).
  - File extension radio selector (`All`, `JS`, `JSON`, and `Custom` extensions).
  - Dynamic filename search filter with comma-delimited multi-term support (e.g. `cam, cin`) and 500ms trailing debounce rate-limiting.
  - "Contains" file content search entry with manual "Find" activation and "Clear" button.
  - **Template Management Controls:**
    - Template selection dropdown (`CTkOptionMenu`) listing all saved `.json` templates from `E:\DOCU\templates\`.
    - "💾 Save Selection as Template..." button prompting for a template name and persisting the active target folder, filter settings, selected files/folders, and tree view states.
    - "🔄" instant template dropdown rescan button.
    - "📂 Open Templates Folder" button opening `E:\DOCU\templates\` in Windows Explorer for direct file-based removal.
    - Automatic cross-folder loading: selecting a template automatically navigates to its root directory, rescans files, and applies all template checklist selections.
- **Treeview Checklist Panel (`ttk.Treeview` + `CTkScrollbar`):**
  - Native, high-performance C-level Treeview styled for Dark mode (`#2b2b2b` background, `#1f6aa5` selection).
  - Simulates interactive checkboxes using Unicode characters (`☑` and `☐`), permanently eliminating Canvas redraw lag during window movement.
  - Organizes candidate files into a hierarchical directory tree with folder expand/collapse support.
  - Preserves exact folder open/collapsed states and vertical scroll position across rescans, filters, and report aggregations via `_get_tree_folder_states()` and path set comparisons, preventing unwanted full-tree expansion.
  - Preserves user file selections via opt-in `selected_paths` and `_last_scan_context` tracking so externally created or edited files are never auto-selected on Rescan or Regenerate.
  - Bidirectional cascading logic: clicking a folder toggles all descendant files and subfolders; clicking a file toggles its state and synchronizes ancestor folder check states.
  - Bulk action controls: `Collapse`, `Expand`, `All`, `None`, and `Invert`.
  - Double-click file preview hook.
- **Right-Hand Preview & Inspection Panel:**
  - Fast readiness summary and source code inspection.
  - Displays full aggregate report output upon compilation with safe RAM preview capping (10,000 lines).
  - "📋 Copy All" button to stream reports directly from disk to Windows clipboard.
- **Footer Status Bar:**
  - Real-time tally of selected files vs total candidates (`Files to Aggregate (X/Y selected)`).
  - "Create Aggregate" / "🔄 Regenerate" dynamic action button.
  - "📂 Open Reports" explorer shortcut.

### `src/utils/aggregator.py`
- **`generate_tree_map()`**: Converts a list of relative file paths into a clean ASCII tree representation at the top of the aggregate report.
- **`collect_files_for_aggregation()`**: Scans directories with support for recursive or top-level scanning (`recursive: bool`), filtering by extension ('JS' strictly matches only `.js` files, 'JSON', 'All', or user-defined custom extensions), comma-delimited multi-term filename matching (`search_query`), and 64KB chunk-based streaming content search (`contains_query`) with zero RAM accumulation.
- **`create_aggregate_file()`**: Compiles all target or pre-selected files (`selected_files: List[Dict]`) into a single unified report formatted with:
  - Header report metadata and recursion status.
  - Hierarchical tree map reflecting included files.
  - File comment headers (`// FILE:`, `// PATH:`, `// FULL PATH:`).
  - Explicit line numbering on every line in `<line_number>::<line_content>` format.
  - Automatically saved to `E:\DOCU\Reports\`.

### `src/utils/file_scanner.py`
- **`scan_directory()`**: Recursively or flatly scans directories, filtering out ignored folders (`.git`, `__pycache__`, `backups`, `results`, `Reports`), with support for comma-delimited multi-term search tokens.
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
- **Native High-Performance `ttk.Treeview` Engine**: The UI replaces heavy `CTkCheckBox` canvas assemblies with a single native OS / C-level `ttk.Treeview` widget. Checkboxes are simulated with Unicode characters (`☑` / `☐`). All artificial render capping (`MAX_WIDGETS`) is eliminated, allowing instantaneous rendering of 1,000+ files with zero window redraw lag or mouse-locking during `<Configure>` events.
- **2 Hz (500ms) Debounced Rate-Limiting**: All dynamic directory rescans and search filter operations are throttled to a maximum frequency of twice per second (500ms), eliminating GUI thread locking during rapid keystroke entry.

## Verification Protocol
All milestones are validated with automated verification scripts that log operational results:
- `verify_milestone_v20.py`: Validates that externally created files, externally edited files on Rescan, and externally edited files newly matching an active `Contains:` filter are never auto-selected (`results/v0.20/operational_log.txt`).
- `verify_milestone_v19.py`: Validates folder and file selection templates, JSON storage in `templates/`, automatic cross-folder navigation upon template selection, selective aggregation from template, and dynamic dropdown synchronization upon file deletion (`results/v0.19/operational_log.txt`).
- `verify_milestone_v18.py`: Validates tree state preservation during report aggregation, verifying that collapsed folders remain collapsed, expanded folders remain open, and tree structure is retained across disk file mutations (`results/v0.18/operational_log.txt`).
- `verify_milestone_v17.py`: Validates default application opening folder configuration (`E:\FLOW-ER\packages\mindscape\raw_mindscape\js`), entry box text synchronization, explicit override behavior, and complete sandbox aggregation (`results/v0.17/operational_log.txt`).
- `verify_milestone_v16.py`: Validates comma-delimited multi-term filename search (e.g. `"cam, cin"`), case-insensitivity, whitespace trimming, trailing comma tolerance, scanner parity, live GUI Treeview synchronization, combination with JS file type filtering, and selective report aggregation (`results/v0.16/operational_log.txt`).
- `verify_milestone_v15.py`: Validates "Contains" content search, manual "Find" activation (zero auto-activation on typing), "Clear" button restoration, <Return> shortcut, combined filename + content search, and selective report aggregation (`results/v0.15/operational_log.txt`).
- `verify_milestone_v14.py`: Validates single-window `DocuApp` consolidation, native `ttk.Treeview` 1,000+ file rendering without capping, 0-lag window resizing (<90ms/event), bidirectional cascading toggle logic, bulk controls, and selective aggregation (`results/v0.14/operational_log.txt`).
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

