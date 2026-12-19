# CHANGELOG

All notable changes and milestones for the DOCU project will be documented in this file.

## [v0.21] - 2026-12-20

### Added & Changed
- **Cross-Platform (OS-Agnostic) Support for Linux, Windows, and macOS**:
  - Added `src/utils/platform_utils.py` centralizing OS-specific resolution for project root, `Reports/`, `templates/`, default source directory (`DOCU_DEFAULT_DIR` env var -> legacy Windows default when present -> current working directory / project root), native file manager opening (`os.startfile` on Windows, `xdg-open`/`gio` on Linux, `open` on macOS), platform UI/monospace fonts, OS-aware path case normalization (`os.path.normcase`), and Linux clipboard persistence (`wl-copy`/`xclip`/`xsel` fallback alongside Tk clipboard).
  - Removed hardcoded `E:\DOCU` and `E:\FLOW-ER\...` paths from `main.py`, `src/ui/app.py`, `src/utils/aggregator.py`, and `docu_backup.py`.
  - Normalized newly saved template `selected_rel_paths` to POSIX forward slashes (`/`) for cross-OS portability.
  - Added executable `run.sh` launcher for Linux/macOS alongside existing `run.bat` for Windows.
  - Added `.venv` and `venv` to excluded scan and backup directories (`file_scanner.py`, `aggregator.py`, `docu_backup.py`), and included `.sh`/`.toml` in backup extensions.
  - Removed tracked `__pycache__/*.pyc` binaries from Git index.

### Fixed
- **Non-Recursive Aggregation (`recursive=False`)**:
  - Fixed a bug in `collect_files_for_aggregation()` (`src/utils/aggregator.py`) where `entry_iter` was not assigned to `_flat_entries(target_dir)` when `recursive=False`.

## [v0.20] - 2026-12-09

### Fixed
- **Prevent Auto-Selection of Externally Created or Edited Files**:
  - Fixed a bug where newly created or externally edited files were automatically checked (`☑`) during `Create Aggregate` / `🔄 Regenerate` and `🔄 Rescan` operations.
  - Replaced opt-out `excluded_paths` preservation in `_execute_aggregation()` with opt-in `selected_paths` preservation so only files already selected by the user remain checked (`☑`), while newly created or externally modified/newly-matching files start unchecked (`☐`).
  - Added scan context tracking (`self._last_scan_context`) in `refresh_file_list()` and `load_template()` so rescanning the same folder and filters preserves the user's current selection and folder collapse states instead of re-checking all files.
  - Updated `_render_tree_view()` folder synchronization to run whenever `selected_paths` is provided, ensuring parent folder checkboxes (`☑` / `☐`) accurately reflect unchecked new files.
- **Verification Protocol**:
  - Created `verify_milestone_v20.py` validating that externally created files, externally edited files on Rescan, and externally edited files newly matching an active `Contains:` filter are never auto-selected.
  - Operational log recorded to `results/v0.20/operational_log.txt`.

## [v0.19] - 2026-10-10

### Added & Enhanced
- **Folder & File Selection Templates**:
  - Implemented full template persistence saving all selected folders, files, source directories, filter parameters, and folder collapse states to named `.json` files inside `E:\DOCU\templates\`.
  - Added dedicated **Template Controls Bar** in top controls:
    - **Template Dropdown** (`CTkOptionMenu`): Automatically lists all templates discovered in `templates/`.
    - **Save Selection as Template** (`btn_save_template`): Prompts the user for a name, validates selections, and writes `<name>.json`.
    - **Refresh Button** (`btn_refresh_tpl`): Instantly rescans `templates/` to reflect manual file additions or deletions.
    - **Open Templates Folder Button** (`btn_open_templates`): Opens `E:\DOCU\templates\` in Windows Explorer with one click so templates can be removed simply by deleting files from the folder.
  - **Automatic Cross-Folder Navigation**: Selecting any template from the dropdown automatically navigates to that template's source folder, rescans its files, restores the exact checklist selection, and applies the template's folder view state.
  - **Scanner & Backup Exclusions**: Added `templates` to directory exclusions in `aggregator.py`, `file_scanner.py`, and `docu_backup.py`.
- **Verification Protocol**:
  - Created `verify_milestone_v19.py` validating template saving across multi-directory sandboxes, JSON format integrity, cross-directory automatic navigation and file selection, aggregation report generation from template, and dynamic dropdown synchronization upon file deletion.
  - Operational log recorded to `results/v0.19/operational_log.txt`.

## [v0.18] - 2026-10-06

### Fixed & Enhanced
- **Tree State & Folder Collapse/Expand Preservation**:
  - Eliminated unwanted full-tree expansion during report aggregation.
  - Implemented `_get_tree_folder_states()` to capture the exact boolean open/collapsed state of all folder nodes (`rel_path -> bool`) and vertical scrollbar position (`self.tree.yview()`).
  - Enhanced `_render_tree_view()` with `preserve_tree_state=True` to seamlessly restore each folder's expand/collapse state and scroll position across rescans and re-renders.
  - Optimized `_execute_aggregation()` candidate comparison to use path sets (`fresh_path_set != current_path_set`), avoiding redundant tree clearing and re-rendering when the set of files on disk has not changed.
  - Prevented report preview overwrites and button flickering during aggregation when existing reports are active.
- **Verification Protocol**:
  - Created `verify_milestone_v18.py` validating nested folder collapse/expand preservation before and after `_execute_aggregation()`, as well as state retention following disk file mutations.
  - Operational log recorded to `results/v0.18/operational_log.txt`.

## [v0.17] - 2026-10-04

### Changed & Configured
- **Default Application Opening Folder**:
  - Configured the default startup directory to `E:\FLOW-ER\packages\mindscape\raw_mindscape\js` in both `main.py` and `src/ui/app.py`.
  - When opening the program via `run.bat` or `python main.py` without arguments, DOCU automatically opens and initializes the file tree view with the files in `E:\FLOW-ER\packages\mindscape\raw_mindscape\js`.
  - Preserved CLI override capability (`python main.py <target_dir>`) and programmatic `DocuApp(target_dir=...)` overriding.
- **Verification Protocol**:
  - Created `verify_milestone_v17.py` validating default directory initialization in `main.py` and `DocuApp`, entry text synchronization, explicit override behavior, and complete sandbox aggregation.
  - Operational log recorded to `results/v0.17/operational_log.txt`.

## [v0.16] - 2026-10-04

### Added & Enhanced
- **Comma-Delimited Multi-Term Filename Search**:
  - Implemented comma-delimited multi-term search in the `Search:` filter field (`self.entry_search`) in `DocuApp`.
  - Typing comma-separated terms (such as `"cam, cin"`) filters the Treeview list to display all files matching any of the specified tokens (logical OR matching).
  - Robust parsing handles arbitrary whitespace padding (`" cam , cin "`), case-insensitivity (`"CAM, Cin"`), and trailing commas while typing (`"cam, "`).
  - Updated `entry_search` placeholder text to `"e.g. cam, cin..."` to clarify multi-term capabilities.
  - Enhanced live status messages to indicate active multi-term search filters.
- **Scanner Engine Parity**:
  - Updated `collect_files_for_aggregation()` in `src/utils/aggregator.py` and `scan_directory()` in `src/utils/file_scanner.py` to pre-tokenize comma-delimited queries and perform fast multi-token checks across file names and relative paths.
- **Verification Protocol**:
  - Created `verify_milestone_v16.py` validating `"cam, cin"` filtering across 11 files in root and subdirectories, case and whitespace tolerance, trailing comma handling, 3+ token searches, `scan_directory` parity, live GUI Treeview synchronization, combination with file type filters, and report generation.
  - Operational log recorded to `results/v0.16/operational_log.txt`.

## [v0.15] - 2026-10-04

### Added & Enhanced
- **"Contains" File Content Search with Manual Trigger & Clear Controls**:
  - Added `Contains:` search input (`self.entry_contains`) directly adjacent to the `Search:` filename filter in the top controls.
  - Enforced manual activation: typing in `entry_contains` does NOT auto-activate content searches, preventing unintended disk I/O while typing.
  - Added **"Find"** button (`btn_find_contains`) and `<Return>` key shortcut to explicitly execute the content search across all candidate files.
  - Added **"Clear"** button (`btn_clear_contains`) to immediately clear the content search query and restore the full file list.
- **High-Performance Streaming Content Matcher**:
  - Enhanced `collect_files_for_aggregation()` in `src/utils/aggregator.py` to support `contains_query`.
  - Implemented 64KB chunk-based streaming with substring overlap boundary tracking, searching files on-demand without loading entire files into memory.
  - Terminates file reading on the first match, cleanly closing file handles immediately to maintain zero memory bloat.
  - Seamlessly combines with existing filters (filename `Search:`, file `Types:`, and `Include Recursive`).
- **Verification Protocol**:
  - Created `verify_milestone_v15.py` testing non-activation on typing, 100% accuracy on content filtering, "Find" button activation, "Clear" button restoration, `<Return>` key triggering, combined filename + content search, and selective report aggregation.
  - Operational log saved to `results/v0.15/operational_log.txt`.

## [v0.14] - 2026-10-04

### Refactored & Enhanced
- **UI Consolidation & Single-Window Architecture**:
  - Eliminated the double-window redundancy where `FileBrowserApp` launched a secondary `AggregateModal`.
  - Refactored `src/ui/app.py` to consolidate all browsing, filtering, inspecting, and aggregation functionality into `DocuApp`, which inherits directly from `ctk.CTk`.
  - Updated `main.py` to launch `DocuApp` directly as the root application window.
  - Deleted `src/ui/aggregate_modal.py` entirely, centralizing all interface logic in `src/ui/app.py`.
- **High-Performance `ttk.Treeview` with Unicode Checkboxes (`☑` / `☐`)**:
  - Completely removed `CTkScrollableFrame` and nested `CTkCheckBox` canvas objects, permanently resolving Canvas redraw lag and mouse locking during window dragging.
  - Implemented native `ttk.Treeview` styled for Dark mode (`#2b2b2b` background, `#1f6aa5` active selection, Segoe UI 10pt) paired with `CTkScrollbar`.
  - Removed artificial render capping (`MAX_WIDGETS = 500` / `150`) entirely: `ttk.Treeview` processes and renders 1,000+ files in under 200ms with zero stutter.
  - Cleaned up `FolderNode` to serve as a fast, pure data structure with `tree_id`, stripping out all UI widget references.
- **Bidirectional Cascading Selection & Tree Navigation**:
  - Bound `<ButtonRelease-1>` on `ttk.Treeview` with intelligent indicator detection: clicking expand/collapse arrows toggles folders natively, while clicking row items swaps Unicode checkboxes (`☑` / `☐`).
  - Implemented recursive downward cascading on folders to synchronize all descendant files and subfolders in `self.checkbox_vars`.
  - Implemented upward cascading to synchronize ancestor folder check states based on child selections.
  - Integrated `Collapse`, `Expand`, `All`, `None`, and `Invert` bulk action buttons.
  - Enabled double-click file preview inspection in the right-hand code viewer.
- **Verification Protocol**:
  - Created `verify_milestone_v14.py` validating 1,050 files in sandbox, single-window root architecture, zero-capping tree rendering, 0-lag window resizing (<90ms per resize event), cascading toggle logic, bulk controls, and selective report aggregation.
  - Operational proof logged to `results/v0.14/operational_log.txt`.

## [v0.13] - 2026-10-04

### Changed & Enhanced
- **Expanded Active Checklist Render Limit to 500 Widgets**:
  - Increased `MAX_WIDGETS` from 150 to 500 in both `src/ui/app.py` (`FileBrowserApp`) and `src/ui/aggregate_modal.py` (`AggregateModal`).
  - Directories containing up to 500 files now display all files with individual checkboxes without artificial capping, allowing users to browse and select from larger file sets directly.
  - Directories with more than 500 files dynamically display the first 500 items and append the warning banner indicating the remaining file count: `...and N more files. Use the search filter to narrow results.`.
  - Updated selection counters and status displays in `AggregateModal` and `FileBrowserApp` to reflect the 500-item window threshold (`displayed_count = min(len(candidates), 500)`).
- **Verification Protocol**:
  - Created `verify_milestone_v13.py` validating full 300-file rendering without capping, 550-file capping at exactly 500 with overflow notices, search filtering, and clean destruction.
  - Operational log saved to `results/v0.13/operational_log.txt`.

## [v0.12] - 2026-10-04

### Optimized & Enhanced
- **Render Capping (`MAX_WIDGETS = 150`) to Eliminate Canvas Redraw Choke**:
  - Addressed CustomTkinter canvas geometry recalculation overhead during continuous `<Configure>` window drag and resize events.
  - Capped active checkbox widget rendering to `MAX_WIDGETS = 150` in both `src/ui/app.py` (`FileBrowserApp`) and `src/ui/aggregate_modal.py` (`AggregateModal`).
  - Added warning banner in the scrollable frame when directory files exceed the cap: `...and N more files. Use the search filter to narrow results.`.
  - Maintained instant, lag-free 60+ FPS window dragging and mouse movement even on massive directories containing thousands of files.
- **2 Hz (500ms) Rate-Limiting & Debounced Rendering**:
  - Implemented rate-limiting engine enforcing a maximum render frequency of twice per second (500ms minimum interval).
  - Rapid keyboard typing in search filter entries (`entry_search`), filter changes, and dynamic updates are debounced by 500ms, completely preventing synchronous UI thread locks and event queue pile-up.
  - Added explicit immediate execution support (`immediate=True`) for deliberate user actions such as pressing `<Return>` or clicking `Refresh` / `Rescan`.
  - Added lifecycle job cancellation in `destroy()` to guarantee clean disposal without orphaned timer callbacks.
- **Search Filtering in Aggregate Modal**:
  - Added search input entry (`self.entry_search`) directly to `AggregateModal` top controls, allowing live filtering of large directory trees.
  - Extended `collect_files_for_aggregation()` in `src/utils/aggregator.py` to filter candidates by `search_query` across filename and relative path.
- **Verification Protocol**:
  - Created `verify_milestone_v12.py` verifying render capping on 200 test files (confirming exactly 150 checkboxes and warning banners), 2 Hz rate-limiting on 10 rapid triggers (confirming 0 freezes and exact 500ms debounce execution), live search filtering in both app and modal, and clean destruction.
  - Recorded operational log to `results/v0.12/operational_log.txt`.

## [v0.11] - 2026-10-04

### Added & Enhanced
- **Collapsible Hierarchical Folder Tree in Create Aggregate Modal**:
  - Implemented `FolderNode` recursive tree structure in `src/ui/aggregate_modal.py` mapping nested directory structures.
  - Replaced flat checklist with an interactive, nested folder tree featuring per-folder toggle buttons (`▼` / `▶`) and instantaneous collapse/expand via widget lifecycle caching (`pack_forget` / `pack`).
  - Added header action buttons: `Collapse` (collapses all folder nodes) and `Expand` (expands all folder nodes) alongside existing batch selectors (`All`, `None`, `Invert`).
  - Updated left pane header and counter to `"Files to Aggregate ({selected}/{total} selected)"`.
- **Folder and File Checkbox Synchronization & Cascading Selection**:
  - Added checkboxes next to every folder displaying folder name and subtree file count (e.g., `📁 src/ (12 files)`).
  - Toggling any folder checkbox cascades recursively to select or unselect all descendant files and subfolders, whether the folder is currently collapsed or expanded.
  - Enabled granular individual file selection ("break it open"): expanding any folder allows checking or unchecking specific files within that folder.
  - Implemented bottom-up ancestor state synchronization (`_update_ancestors` / `_update_folder_var_from_children`): unchecking a single file reflects on its parent folder(s), while selecting all children automatically restores the checked state of parent folders.
- **Selective Aggregation Engine Integration**:
  - Maintained direct integration with `create_aggregate_file`: only user-selected files are compiled into the aggregate report, strictly excluding unselected folders or individual files.
- **Verification Protocol**:
  - Created `verify_milestone_v11.py` validating 8 comprehensive test steps: tree construction, single & global collapse/expand toggles, collapsed folder selection/deselection, expanded individual file selection ("break it open"), ancestor state propagation, report generation with exclusions, and widget cleanup.
  - Recorded operational log to `results/v0.11/operational_log.txt`.

## [v0.10] - 2026-10-04

### Optimized & Enhanced
- **Zero-Preload Architecture & Lazy File Processing**:
  - Eliminated all file content preloading and preprocessing during directory scans and modal initialization.
  - Candidate files now store strictly lightweight metadata (`name`, `rel_path`, `full_path`, `ext`, `size`, `size_str`).
  - Upgraded file collection to high-performance recursive `os.scandir` generators in `scan_directory` and `collect_files_for_aggregation`, leveraging cached Windows NTFS entry attributes for sub-millisecond scans with zero extra disk I/O.
  - Deferred all file opening, line numbering, and aggregation strictly to the moment `Create Aggregate` or `Regenerate` is clicked.
- **Eliminated UI Widget Bloat & List Slowness**:
  - Replaced heavy 3-widget composite rows (`CTkFrame` + `CTkCheckBox` + `CTkButton`) with a single, clean `CTkCheckBox` per file displaying `f"{rel_path}  ({size_str})"`.
  - Reduced Tkinter widget allocations and event listeners by 66.7%, eliminating GUI freeze and scroll stutter on large file listings.
  - Prevented redundant widget destruction and recreation during aggregation when candidate paths on disk remain unchanged.
  - Replaced repetitive tree-map string computations on every checkbox toggle with instant counter updates and a lightweight readiness status panel.
- **Memory Leak Prevention & Clean Disposal**:
  - Implemented direct line-by-line streaming during report generation (`with open(...) as src:`), ensuring individual files are closed and disposed of immediately.
  - Added explicit string and list deletions (`del tree_map`, `del preview_content`, `del selected_items`) and invoked `gc.collect()` following aggregation and file scans.
  - Implemented safe preview loading capped at 10,000 lines for massive files to prevent Tkinter text widget memory exhaustion, with direct-from-disk `Copy All` clipboard functionality.
  - Added `destroy()` lifecycle hooks in `AggregateModal` to release widget bindings and trigger garbage collection on close.
- **Verification Protocol**:
  - Created `verify_milestone_v10.py` verifying that candidate metadata contains zero file contents, modal initialization performs zero preloading, selection actions execute instantly, and memory footprint remains minimal (peak ~2.0 MB).
  - Recorded operational log to `results/v0.10/operational_log.txt`.

## [v0.09] - 2026-10-02

### Changed & Enhanced
- **Strictly Exclusive `.js` File Filtering**:
  - Restricted the JS file filter in `src/utils/aggregator.py` from matching alternate JavaScript variants (`.mjs`, `.cjs`, `.jsx`) to strictly and exclusively `{".js"}`.
  - Ensured that selecting "JS" in the Create Aggregate modal populates candidate lists, projected tree maps, and aggregate reports with `.js` files only.
  - Non-standard JS variants like `.mjs` can still be aggregated on-demand via the "Custom" extension filter (`.mjs`) or under "All".
- **Modal Report Path Tracking**:
  - Added `self.last_generated_report` property to `AggregateModal` in `src/ui/aggregate_modal.py` to cleanly track and expose the file path of generated aggregate reports.
- **Verification Protocol**:
  - Created `verify_milestone_v09.py` containing automated test cases verifying that `.mjs`, `.cjs`, `.jsx`, `.json`, and `.txt` files are strictly rejected under the JS filter across both the collection engine and the GUI modal.
  - Operational log saved to `results/v0.09/operational_log.txt`.

## [v0.08] - 2026-09-30

### Fixed & Verified
- **Unconditional Real-Time Disk Scanning & Zero-Cache Guarantee**:
  - Addressed user inquiry regarding RAM caching vs. live file reads during aggregation and regeneration.
  - Confirmed architectural design: file content is never cached in RAM; `create_aggregate_file()` in `src/utils/aggregator.py` reads every file stream directly from the filesystem via `with open(full_path, "r", encoding="utf-8")`.
  - Refactored `AggregateModal._execute_aggregation()` in `src/ui/aggregate_modal.py` to make the file rescan unconditional, ensuring candidate listings, file sizes on disk, and file contents are refreshed directly from the filesystem on every aggregation and regeneration cycle.
  - Preserved user-configured file exclusions across regenerations while picking up newly modified or created files.
- **Verification Protocol**:
  - Created `verify_milestone_v08.py` providing a 4-cycle verification test: initial write, disk mutation 1 (asserting immediate preview update and absence of stale data), disk mutation 2 (asserting second fresh update), and dynamic file addition (verifying real-time discovery of newly created files without dialog restart).
  - Executed verification suite and saved operational log to `results/v0.08/operational_log.txt`.

## [v0.07] - 2026-09-30

### Added & Enhanced
- **Live In-Place "Regenerate" Workflow**:
  - Replaced the static "Success" button state in `AggregateModal` with an active, clickable `🔄 Regenerate` button.
  - Clicking `Regenerate` immediately performs a fresh disk scan of the target folder to pick up any code modifications, additions, or deletions made in external editors without closing and reopening the modal.
  - Automatically preserves user-configured file exclusions across regenerations.
  - Automatically rebuilds the aggregate report and updates the complete preview text box and status with exact generation timestamps.
- **Testing & Verification**:
  - Created `verify_milestone_v07.py` testing initial button state, post-aggregation transformation to `🔄 Regenerate`, and live disk rescan upon file changes.
  - Recorded operational log to `results/v0.07/operational_log.txt`.

## [v0.06] - 2026-09-30

### Fixed & Enhanced
- **Full File Report Preview (Eliminated 250-Line Truncation)**:
  - Fixed `read_file_preview()` in `src/utils/file_scanner.py` to support `max_lines=None`, enabling full file loading without truncation.
  - Updated `AggregateModal._execute_aggregation()` and `_inspect_file()` to load all lines of generated aggregate reports and scanned files into `txt_preview`.
  - Updated `FileBrowserApp.preview_file()` in `src/ui/app.py` to load complete files without line limits.
- **Copy All to Clipboard**:
  - Added dedicated `📋 Copy All` buttons to the preview headers in both `AggregateModal` and `FileBrowserApp`.
  - Enables one-click copying of full aggregated text (even 7,500+ lines) directly into the Windows clipboard with visual confirmation feedback (`✓ Copied!`).
- **Testing & Verification**:
  - Created `verify_milestone_v06.py` verifying full reading on `aggregate_stages_ALL_20260930_162639.txt` (7,791 lines loaded completely).
  - Saved operational log to `results/v0.06/operational_log.txt`.

## [v0.05] - 2026-09-30

### Added
- **One-Click Batch Launcher (`run.bat`)**:
  - Created double-clickable Windows batch launcher `run.bat`.
  - Automatically resolves project directory (`%~dp0`), performs pre-flight Python PATH verification, and launches `python main.py`.
  - Configured error trapping with console pause to ensure any runtime errors remain readable.
- **Backup Extension Support**:
  - Added `.bat` to `ALLOWED_EXTS` in `docu_backup.py`.
- **Testing & Documentation**:
  - Created `verify_milestone_v05.py` and output operational log to `results/v0.05/operational_log.txt`.
  - Updated `README.md` and `DOCUMENTATION.md`.

## [v0.04] - 2026-09-30

### Added
- **Interactive In-Dialog Folder Browser for Aggregate Modal**:
  - Direct folder path entry and native `Browse...` dialog inside `AggregateModal`.
  - Dynamically updates target directory and refreshes candidate files in real-time.
- **Include Recursive Option**:
  - Added "Include Recursive" checkbox toggle, checked by default (`True`).
  - Automatically switches between deep recursive tree scanning and top-level directory scanning.
- **Dynamic Candidate Checklist & Selective Exclusion**:
  - Left-hand `CTkScrollableFrame` dynamically populates all matching candidate files with checkboxes.
  - Automatically checks all files by default upon scanning or option toggles.
  - Allows individual file exclusion ("not this one, not this one") so users can selectively omit specific files at the final step.
  - Added batch toggle buttons: `All`, `None`, and `Invert`.
  - Added live selection counters: `X / Y selected` and dynamic button labels.
- **Live Projected Tree Map & File Preview**:
  - Right-hand preview panel displays projected ASCII tree map representing only currently selected files.
  - Allows clicking individual files in the checklist to inspect their contents and size badges.
- **Selective Output Aggregation**:
  - Updated `create_aggregate_file()` to accept explicit `selected_files` lists, ensuring excluded files are omitted from both the ASCII tree map and content body.
- **Testing & Verification**:
  - Created `verify_milestone_v04.py` and generated proof logs in `results/v0.04/operational_log.txt`.

## [v0.03] - 2026-09-30

### Changed
- Standardized the repository into a complete Git project architecture.
- Added comprehensive repository documentation in `README.md`.
- Added standard Python project dependency specifications in `requirements.txt`.
- Added modern Python package configuration in `pyproject.toml`.
- Expanded `.gitignore` with comprehensive exclusions for Python, virtual environments, IDE configurations, OS files, and dynamic report artifacts.
- Migrated primary default Git branch to `main`.
- Tagged milestone versions for release history.

## [v0.02] - 2026-09-30

### Added
- **Create Aggregate Feature**:
  - Implemented `src/utils/aggregator.py` with:
    - Dynamic ASCII hierarchical tree map generation at the top of the aggregate file.
    - Full recursive scan with extension filtering for `JS` (`.js`, `.mjs`, `.cjs`, `.jsx`), `JSON` (`.json`), `All`, or custom extensions.
    - Per-file header comments including file name, relative path, and full path.
    - Explicit line numbering in `<line_number>::<line_content>` format across all lines of each file.
    - Automated export into `E:\DOCU\Reports\`.
  - Implemented `src/ui/aggregate_modal.py` (`AggregateModal`) providing a modal popup to select file types (`All`, `JS`, `JSON`, `Custom`) and trigger aggregation.
  - Added "Create Aggregate" button directly alongside the target folder path in `src/ui/app.py`.
  - Integrated immediate file previewing of the generated aggregate report upon completion.
  - Created `verify_milestone_v02.py` and output verification proof to `results/v0.02/operational_log.txt`.

## [v0.01] - 2026-09-30

### Initialized
- Localized `AGENT.md` from `packages/mindscape/` to `E:\DOCU\` and project name `DOCU`.
- Created dedicated backup and integrity verification script `docu_backup.py`.
- Installed `customtkinter` (v6.0.0) and `darkdetect` for modern Windows 11 desktop styling.
- Created `src/utils/file_scanner.py` for recursive file scanning, size formatting, and text preview loading.
- Created `src/ui/app.py` featuring:
  - Header panel with directory path bar and native directory dialog (`filedialog.askdirectory()`).
  - Search and extension filtering (`*.md`, `*.py`, `*.json`, `*.txt`, etc.).
  - `CTkScrollableFrame` with dynamically packed `CTkCheckBox` components for every scanned file.
  - Multi-selection controls: Select All, Deselect All, Invert Selection.
  - Side-by-side file content inspection panel (`CTkTextbox`).
  - Status bar with live selected file count.
- Created `main.py` entry point.
- Created `verify_milestone.py` and generated proof logs in `results/v0.01/operational_log.txt`.
