import os
import time
import datetime
import json
import customtkinter as ctk
from tkinter import ttk, filedialog
from typing import Optional, Callable, List, Dict, Any, Set
from src.utils.aggregator import (
    collect_files_for_aggregation,
    create_aggregate_file,
    generate_tree_map
)
from src.utils.file_scanner import read_file_preview, format_size
from src.utils.platform_utils import (
    copy_to_clipboard,
    get_default_source_dir,
    get_mono_font_family,
    get_reports_dir,
    get_templates_dir,
    get_ui_font,
    normalize_path_key,
    normalize_rel_key,
    normalize_rel_path,
    open_in_file_manager,
)

class FolderNode:
    """Lightweight data structure mapping hierarchical folder/file structure to Treeview."""
    def __init__(self, name: str, rel_path: str, is_root: bool = False):
        self.name = name
        self.rel_path = rel_path
        self.is_root = is_root
        self.subfolders: Dict[str, "FolderNode"] = {}
        self.files: List[Dict[str, Any]] = []
        self.total_file_count: int = 0
        self.is_expanded: bool = True
        self.parent: Optional["FolderNode"] = None
        self.tree_id: str = ""

class DocuApp(ctk.CTk):
    """
    Consolidated, single-window DOCU application.
    Integrates live folder browsing, selective file inclusion, and instant report aggregation
    powered by a high-performance native ttk.Treeview with Unicode checkboxes.
    """
    def __init__(
        self,
        target_dir: Optional[str] = None,
        initial_dir: Optional[str] = None,
        on_success_callback: Optional[Callable[[str], None]] = None,
        templates_dir: Optional[str] = None,
        output_dir: Optional[str] = None
    ):
        super().__init__()

        # Appearance & Themes
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        chosen_dir = target_dir or initial_dir or get_default_source_dir()
        self.target_dir = os.path.abspath(chosen_dir) if os.path.exists(chosen_dir) else os.path.normpath(chosen_dir)
        self.on_success_callback = on_success_callback
        self.output_dir = os.path.abspath(output_dir) if output_dir else get_reports_dir()
        self.templates_dir = os.path.abspath(templates_dir) if templates_dir else get_templates_dir()
        os.makedirs(self.templates_dir, exist_ok=True)

        self.scanned_candidates: List[Dict[str, Any]] = []
        self.checkbox_vars: Dict[str, ctk.BooleanVar] = {}
        self.all_folder_nodes: List[FolderNode] = []
        self.root_folder_node: Optional[FolderNode] = None
        self.active_preview_path: str = ""
        self.has_aggregated: bool = False
        self.last_generated_report: Optional[str] = None
        self.active_contains_query: str = ""
        self._last_scan_context: Optional[tuple] = None

        # Rate limiting and render throttling (500ms debounce)
        self._last_render_time: float = 0.0
        self._pending_render_job = None

        # Window configuration
        self.title("DOCU — Code & Documentation Aggregator")
        self.geometry("1150x720")
        self.minsize(900, 560)

        # ttk.Treeview Dark Theme Styling
        style = ttk.Style(self)
        style.theme_use("default")
        style.configure(
            "Treeview",
            background="#2b2b2b",
            foreground="white",
            fieldbackground="#2b2b2b",
            borderwidth=0,
            font=get_ui_font(),
            rowheight=24
        )
        style.map("Treeview", background=[("selected", "#1f6aa5")])

        self._build_ui()
        self._refresh_template_dropdown()
        self.refresh_file_list()

    def _build_ui(self):
        # 1. Top Controls: Target Folder, Browse, Rescan, Recursive, File Types, Search
        top_frame = ctk.CTkFrame(self, corner_radius=8)
        top_frame.pack(fill="x", padx=12, pady=(12, 6))

        # Row 1: Target Folder Input & Browse
        row1 = ctk.CTkFrame(top_frame, fg_color="transparent")
        row1.pack(fill="x", padx=10, pady=(8, 4))

        lbl_folder = ctk.CTkLabel(row1, text="Source Folder:", font=ctk.CTkFont(size=13, weight="bold"))
        lbl_folder.pack(side="left", padx=(0, 8))

        self.entry_folder = ctk.CTkEntry(row1, height=32, placeholder_text="Select folder to aggregate...")
        self.entry_folder.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry_folder.insert(0, self.target_dir)
        self.entry_folder.bind("<Return>", lambda e: self._on_folder_entry_changed())

        btn_browse = ctk.CTkButton(
            row1,
            text="📁 Browse...",
            width=100,
            height=32,
            command=self._browse_folder,
            fg_color="#1f6aa5",
            hover_color="#144870"
        )
        btn_browse.pack(side="left", padx=(0, 6))

        btn_rescan = ctk.CTkButton(
            row1,
            text="🔄 Rescan",
            width=80,
            height=32,
            command=lambda: self.schedule_refresh_file_list(immediate=True)
        )
        btn_rescan.pack(side="left")

        # Row 2: Recursive Option, File Type Options, Search Filter
        row2 = ctk.CTkFrame(top_frame, fg_color="transparent")
        row2.pack(fill="x", padx=10, pady=(4, 8))

        # Recursive Checkbox
        self.var_recursive = ctk.BooleanVar(value=True)
        self.chk_recursive = ctk.CTkCheckBox(
            row2,
            text="Include Recursive",
            variable=self.var_recursive,
            command=self.schedule_refresh_file_list,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.chk_recursive.pack(side="left", padx=(0, 14))

        # File type radio buttons
        lbl_types = ctk.CTkLabel(row2, text="Types:", font=ctk.CTkFont(size=12))
        lbl_types.pack(side="left", padx=(0, 6))

        self.type_var = ctk.StringVar(value="All")

        rb_all = ctk.CTkRadioButton(row2, text="All", variable=self.type_var, value="All", command=self.schedule_refresh_file_list)
        rb_all.pack(side="left", padx=(0, 8))

        rb_js = ctk.CTkRadioButton(row2, text="JS", variable=self.type_var, value="JS", command=self.schedule_refresh_file_list)
        rb_js.pack(side="left", padx=(0, 8))

        rb_json = ctk.CTkRadioButton(row2, text="JSON", variable=self.type_var, value="JSON", command=self.schedule_refresh_file_list)
        rb_json.pack(side="left", padx=(0, 8))

        rb_custom = ctk.CTkRadioButton(row2, text="Custom:", variable=self.type_var, value="Custom", command=self.schedule_refresh_file_list)
        rb_custom.pack(side="left", padx=(0, 4))

        self.entry_custom = ctk.CTkEntry(row2, placeholder_text=".py or .md", width=80)
        self.entry_custom.pack(side="left", padx=(0, 12))
        self.entry_custom.bind("<Return>", lambda e: self.schedule_refresh_file_list(immediate=True))

        # Search filter entry (filename search)
        lbl_search = ctk.CTkLabel(row2, text="Search:", font=ctk.CTkFont(size=12))
        lbl_search.pack(side="left", padx=(0, 6))

        self.entry_search = ctk.CTkEntry(row2, placeholder_text="e.g. cam, cin...", width=130)
        self.entry_search.pack(side="left", padx=(0, 10))
        self.entry_search.bind("<KeyRelease>", lambda e: self.schedule_refresh_file_list())

        # Contains filter entry (file content search, manual activation via Find button or Return)
        lbl_contains = ctk.CTkLabel(row2, text="Contains:", font=ctk.CTkFont(size=12))
        lbl_contains.pack(side="left", padx=(0, 6))

        self.entry_contains = ctk.CTkEntry(row2, placeholder_text="Search contents...", width=130)
        self.entry_contains.pack(side="left", padx=(0, 6))
        self.entry_contains.bind("<Return>", lambda e: self._on_contains_search())

        self.btn_find_contains = ctk.CTkButton(
            row2,
            text="Find",
            width=50,
            height=28,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#1f6aa5",
            hover_color="#144870",
            command=self._on_contains_search
        )
        self.btn_find_contains.pack(side="left", padx=(0, 4))

        self.btn_clear_contains = ctk.CTkButton(
            row2,
            text="Clear",
            width=50,
            height=28,
            font=ctk.CTkFont(size=11),
            fg_color="gray35",
            hover_color="gray45",
            command=self._on_contains_clear
        )
        self.btn_clear_contains.pack(side="left")

        # Row 3: Template Management (Drop-down, Refresh, Save Selection, Open Folder)
        row3 = ctk.CTkFrame(top_frame, fg_color="transparent")
        row3.pack(fill="x", padx=10, pady=(2, 6))

        lbl_tpl = ctk.CTkLabel(row3, text="Template:", font=ctk.CTkFont(size=12, weight="bold"))
        lbl_tpl.pack(side="left", padx=(0, 6))

        self.combo_templates = ctk.CTkOptionMenu(
            row3,
            values=["No Templates Saved"],
            width=220,
            height=28,
            command=self._on_template_selected
        )
        self.combo_templates.pack(side="left", padx=(0, 6))

        self.btn_refresh_tpl = ctk.CTkButton(
            row3,
            text="🔄",
            width=32,
            height=28,
            fg_color="gray30",
            hover_color="gray40",
            command=self._refresh_template_dropdown
        )
        self.btn_refresh_tpl.pack(side="left", padx=(0, 10))

        self.btn_save_template = ctk.CTkButton(
            row3,
            text="💾 Save Selection as Template...",
            height=28,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#1f6aa5",
            hover_color="#144870",
            command=self._on_save_template_clicked
        )
        self.btn_save_template.pack(side="left", padx=(0, 8))

        self.btn_open_templates = ctk.CTkButton(
            row3,
            text="📂 Open Templates Folder",
            height=28,
            font=ctk.CTkFont(size=11),
            fg_color="gray30",
            hover_color="gray40",
            command=self._open_templates_dir
        )
        self.btn_open_templates.pack(side="left")

        # 2. Main Body Split: Left = Treeview Checklist, Right = Preview & Inspection
        body_frame = ctk.CTkFrame(self, fg_color="transparent")
        body_frame.pack(fill="both", expand=True, padx=12, pady=6)

        # Left: High-performance ttk.Treeview
        left_box = ctk.CTkFrame(body_frame, width=520, corner_radius=8)
        left_box.pack(side="left", fill="both", expand=False, padx=(0, 6))
        left_box.pack_propagate(False)

        left_header = ctk.CTkFrame(left_box, fg_color="transparent")
        left_header.pack(fill="x", padx=8, pady=(8, 4))

        self.lbl_checklist_title = ctk.CTkLabel(
            left_header,
            text="Files to Aggregate",
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.lbl_checklist_title.pack(side="left")

        btn_collapse = ctk.CTkButton(left_header, text="Collapse", width=58, height=24, font=ctk.CTkFont(size=11), command=self.collapse_all_folders)
        btn_collapse.pack(side="right", padx=(2, 0))

        btn_expand = ctk.CTkButton(left_header, text="Expand", width=50, height=24, font=ctk.CTkFont(size=11), command=self.expand_all_folders)
        btn_expand.pack(side="right", padx=(2, 0))

        btn_invert = ctk.CTkButton(left_header, text="Invert", width=46, height=24, font=ctk.CTkFont(size=11), command=self.invert_selection)
        btn_invert.pack(side="right", padx=(2, 0))

        btn_none = ctk.CTkButton(left_header, text="None", width=42, height=24, font=ctk.CTkFont(size=11), command=self.deselect_all)
        btn_none.pack(side="right", padx=(2, 0))

        btn_all = ctk.CTkButton(left_header, text="All", width=36, height=24, font=ctk.CTkFont(size=11), command=self.select_all)
        btn_all.pack(side="right")

        # Scrollbar and Treeview side-by-side inside left_box
        self.scrollbar = ctk.CTkScrollbar(left_box)
        self.scrollbar.pack(side="right", fill="y", padx=(0, 8), pady=(4, 8))

        self.tree = ttk.Treeview(left_box, selectmode="none", show="tree")
        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=(4, 8))

        self.scrollbar.configure(command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.scrollbar.set)
        self.tree.bind("<ButtonRelease-1>", self._on_tree_click)
        self.tree.bind("<Double-Button-1>", self._on_tree_double_click)

        # Right: Preview & Details
        right_box = ctk.CTkFrame(body_frame, corner_radius=8)
        right_box.pack(side="right", fill="both", expand=True, padx=(6, 0))

        preview_header = ctk.CTkFrame(right_box, fg_color="transparent")
        preview_header.pack(fill="x", padx=10, pady=(8, 4))

        self.lbl_preview_title = ctk.CTkLabel(
            preview_header,
            text="File / Structure Inspector",
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.lbl_preview_title.pack(side="left")

        self.btn_copy_preview = ctk.CTkButton(
            preview_header,
            text="📋 Copy All",
            width=85,
            height=24,
            font=ctk.CTkFont(size=11),
            fg_color="#2c3e50",
            hover_color="#34495e",
            command=self._copy_preview_content
        )
        self.btn_copy_preview.pack(side="right", padx=(8, 0))

        self.lbl_preview_meta = ctk.CTkLabel(
            preview_header,
            text="Click any file to preview",
            font=ctk.CTkFont(size=11),
            text_color="gray60"
        )
        self.lbl_preview_meta.pack(side="right")

        self.txt_preview = ctk.CTkTextbox(right_box, font=ctk.CTkFont(family=get_mono_font_family(), size=11), wrap="none")
        self.txt_preview.pack(fill="both", expand=True, padx=10, pady=(4, 8))
        self.txt_preview.insert("1.0", "Checklist shows files that will be combined into the final report.\nUncheck files you want to exclude.")
        self.txt_preview.configure(state="disabled")

        # 3. Footer Bar: Status, Exit, Create Aggregate, Open Reports
        footer = ctk.CTkFrame(self, corner_radius=8)
        footer.pack(fill="x", padx=12, pady=(6, 12))

        self.lbl_status = ctk.CTkLabel(
            footer,
            text="Ready.",
            font=ctk.CTkFont(size=12),
            text_color="gray70"
        )
        self.lbl_status.pack(side="left", padx=12, pady=8)

        self.btn_exit = ctk.CTkButton(
            footer,
            text="Exit",
            width=80,
            fg_color="gray30",
            hover_color="gray40",
            command=self.destroy
        )
        self.btn_exit.pack(side="right", padx=(6, 12), pady=8)

        self.btn_create = ctk.CTkButton(
            footer,
            text="Create Aggregate",
            width=160,
            fg_color="#28a745",
            hover_color="#218838",
            command=self._execute_aggregation
        )
        self.btn_create.pack(side="right", padx=6, pady=8)

        self.btn_open_folder = ctk.CTkButton(
            footer,
            text="📂 Open Reports",
            width=120,
            fg_color="#17a2b8",
            hover_color="#138496",
            command=self._open_reports_folder
        )
        # Hidden until first aggregate is created

    def _browse_folder(self):
        """Browse to select a new folder."""
        chosen = filedialog.askdirectory(initialdir=self.target_dir, title="Select Source Folder")
        if chosen:
            self.target_dir = os.path.normpath(chosen)
            self.entry_folder.delete(0, "end")
            self.entry_folder.insert(0, self.target_dir)
            self.schedule_refresh_file_list(immediate=True)

    def _on_folder_entry_changed(self):
        path = self.entry_folder.get().strip()
        if os.path.isdir(path):
            self.target_dir = os.path.normpath(path)
            self.schedule_refresh_file_list(immediate=True)
        else:
            self.lbl_status.configure(text=f"Folder not found: {path}", text_color="red")

    def _on_contains_search(self):
        """Activates content search across files in the current view."""
        query = self.entry_contains.get().strip()
        self.active_contains_query = query
        if query:
            self.lbl_status.configure(text=f"Searching file contents for '{query}'...", text_color="cyan")
            self.update()
        self.refresh_file_list()

    def _on_contains_clear(self):
        """Clears the content search field and resets back to listing all files."""
        self.entry_contains.delete(0, "end")
        self.active_contains_query = ""
        self.refresh_file_list()

    # =========================================================================
    # Template Management Methods
    # =========================================================================

    def _get_available_templates(self) -> List[str]:
        """Scans self.templates_dir for valid .json template files."""
        if not hasattr(self, "templates_dir") or not os.path.exists(self.templates_dir):
            return []
        templates = []
        try:
            for entry in os.scandir(self.templates_dir):
                if entry.is_file() and entry.name.lower().endswith(".json"):
                    templates.append(os.path.splitext(entry.name)[0])
        except Exception:
            pass
        templates.sort(key=str.lower)
        return templates

    def _refresh_template_dropdown(self, selected_name: Optional[str] = None):
        """Refreshes the template dropdown menu from disk."""
        if not hasattr(self, "combo_templates"):
            return
        tpl_list = self._get_available_templates()
        if not tpl_list:
            self.combo_templates.configure(values=["No Templates Saved"])
            self.combo_templates.set("No Templates Saved")
        else:
            values = ["Select Template..."] + tpl_list
            self.combo_templates.configure(values=values)
            if selected_name and selected_name in tpl_list:
                self.combo_templates.set(selected_name)
            else:
                self.combo_templates.set("Select Template...")

    def _on_template_selected(self, choice: str):
        """Handles selection of a template from the dropdown menu."""
        if choice in ["Select Template...", "No Templates Saved"]:
            return
        self.load_template(choice)

    def load_template(self, template_name: str) -> bool:
        """
        Loads a template by name: browses to the template's target folder,
        restores filters, rescans files, and applies file and folder selections.
        """
        clean_name = template_name.strip()
        if clean_name.lower().endswith(".json"):
            clean_name = os.path.splitext(clean_name)[0]
        file_path = os.path.join(self.templates_dir, f"{clean_name}.json")
        if not os.path.exists(file_path):
            self.lbl_status.configure(text=f"Template '{clean_name}' not found on disk.", text_color="red")
            self._refresh_template_dropdown()
            return False

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            self.lbl_status.configure(text=f"Failed to read template '{clean_name}': {e}", text_color="red")
            return False

        target_dir = data.get("target_dir")
        if not target_dir or not os.path.exists(target_dir):
            self.lbl_status.configure(text=f"Template source directory not found: {target_dir}", text_color="red")
            return False

        # 1. Switch to template's source folder
        self.target_dir = os.path.normpath(target_dir)
        self.entry_folder.delete(0, "end")
        self.entry_folder.insert(0, self.target_dir)

        # 2. Restore filter parameters
        if "recursive" in data:
            self.var_recursive.set(bool(data["recursive"]))
        if "file_type" in data:
            self.type_var.set(data["file_type"])
        if "custom_ext" in data:
            self.entry_custom.delete(0, "end")
            self.entry_custom.insert(0, data["custom_ext"] or "")
        if "search_query" in data:
            self.entry_search.delete(0, "end")
            self.entry_search.insert(0, data["search_query"] or "")
        if "contains_query" in data:
            self.active_contains_query = data["contains_query"] or ""
            self.entry_contains.delete(0, "end")
            self.entry_contains.insert(0, self.active_contains_query)

        # 3. Collect candidate files
        sel_type = self.type_var.get()
        custom_ext = self.entry_custom.get().strip() if sel_type == "Custom" else None
        is_recursive = self.var_recursive.get()
        search_query = self.entry_search.get().strip() if hasattr(self, "entry_search") else ""
        contains_query = getattr(self, "active_contains_query", "")

        self.scanned_candidates = collect_files_for_aggregation(
            target_dir=self.target_dir,
            file_type=sel_type,
            custom_ext=custom_ext,
            recursive=is_recursive,
            search_query=search_query,
            contains_query=contains_query
        )

        # 4. Map template selected files to excluded_paths
        selected_rel_set = {normalize_rel_key(r) for r in data.get("selected_rel_paths", [])}
        selected_full_set = {normalize_path_key(p) for p in data.get("selected_full_paths", [])}

        excluded_paths = set()
        for item in self.scanned_candidates:
            item_rel = normalize_rel_key(item["rel_path"])
            item_full = normalize_path_key(item["full_path"])
            if (item_rel not in selected_rel_set) and (item_full not in selected_full_set):
                excluded_paths.add(item["full_path"])

        # 5. Render tree view with excluded paths
        self._last_scan_context = (
            normalize_path_key(self.target_dir),
            sel_type,
            custom_ext or "",
            is_recursive,
            search_query,
            contains_query,
        )
        self._render_tree_view(excluded_paths=excluded_paths, preserve_tree_state=False)

        # 6. Apply saved folder open/closed states if stored in template
        saved_folder_states = data.get("folder_states", {})
        if saved_folder_states:
            def _apply_folder_states(item_id: str):
                vals = self.tree.item(item_id, "values")
                if vals and len(vals) >= 2 and vals[1] == "folder":
                    f_key = str(vals[0])
                    if f_key in saved_folder_states:
                        self.tree.item(item_id, open=bool(saved_folder_states[f_key]))
                for ch in self.tree.get_children(item_id):
                    _apply_folder_states(ch)

            for root_id in self.tree.get_children():
                _apply_folder_states(root_id)

        # 7. Update counter, dropdown display, and status
        selected_count = sum(1 for v in self.checkbox_vars.values() if v.get())
        self._update_counter_from_vars()
        self.combo_templates.set(clean_name)
        self.lbl_status.configure(
            text=f"Loaded template '{clean_name}': {selected_count} files selected in {self.target_dir}",
            text_color="#4cd137"
        )
        return True

    def save_selection_as_template(self, template_name: str) -> Optional[str]:
        """
        Saves currently selected files, folders, target folder, and filter state
        into a named JSON file inside self.templates_dir.
        """
        clean_name = template_name.strip()
        for ch in r'\/:*?"<>|':
            clean_name = clean_name.replace(ch, "_")
        clean_name = clean_name.strip(" ._")
        if not clean_name:
            self.lbl_status.configure(text="Invalid template name.", text_color="yellow")
            return None

        selected_items = [
            it for it in self.scanned_candidates
            if self.checkbox_vars.get(it["full_path"]) and self.checkbox_vars[it["full_path"]].get()
        ]
        if not selected_items:
            self.lbl_status.configure(text="No files selected! Please check at least one file to save as a template.", text_color="yellow")
            return None

        os.makedirs(self.templates_dir, exist_ok=True)
        file_path = os.path.join(self.templates_dir, f"{clean_name}.json")

        tpl_data = {
            "name": clean_name,
            "target_dir": self.target_dir,
            "created_at": datetime.datetime.now().isoformat(),
            "file_type": self.type_var.get(),
            "custom_ext": self.entry_custom.get().strip() if self.type_var.get() == "Custom" else "",
            "recursive": self.var_recursive.get(),
            "search_query": self.entry_search.get().strip() if hasattr(self, "entry_search") else "",
            "contains_query": getattr(self, "active_contains_query", ""),
            "selected_rel_paths": [normalize_rel_path(it["rel_path"]) for it in selected_items],
            "selected_full_paths": [it["full_path"] for it in selected_items],
            "folder_states": self._get_tree_folder_states(),
            "total_files": len(selected_items)
        }

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(tpl_data, f, indent=2)

        self._refresh_template_dropdown(selected_name=clean_name)
        self.lbl_status.configure(
            text=f"Template '{clean_name}' saved ({len(selected_items)} files) to templates/{clean_name}.json",
            text_color="#4cd137"
        )
        return file_path

    def _on_save_template_clicked(self, name_override: Optional[str] = None):
        """Prompts for template name and saves current selection."""
        selected_items = [
            it for it in self.scanned_candidates
            if self.checkbox_vars.get(it["full_path"]) and self.checkbox_vars[it["full_path"]].get()
        ]
        if not selected_items:
            self.lbl_status.configure(text="No files selected! Check files/folders to save as a template.", text_color="yellow")
            return

        if name_override is not None:
            name = name_override
        else:
            dialog = ctk.CTkInputDialog(text="Enter a name for this template:", title="Save Selection as Template")
            name = dialog.get_input()

        if not name or not name.strip():
            return

        self.save_selection_as_template(name)

    def _open_templates_dir(self):
        """Opens the templates folder in the native OS file manager."""
        os.makedirs(self.templates_dir, exist_ok=True)
        if os.path.exists(self.templates_dir):
            try:
                open_in_file_manager(self.templates_dir)
            except Exception as e:
                self.lbl_status.configure(text=f"Could not open templates folder: {e}", text_color="red")

    def schedule_refresh_file_list(self, immediate: bool = False):
        """
        Throttles tree refreshes to at most twice per second (500ms debounce/throttle).
        Keyboard and filter updates are debounced by 500ms to keep the UI fluid and prevent freezes.
        Explicit actions (like <Return> or Rescan) execute immediately.
        """
        now = time.time()
        elapsed = now - self._last_render_time

        if self._pending_render_job is not None:
            try:
                self.after_cancel(self._pending_render_job)
            except Exception:
                pass
            self._pending_render_job = None

        if immediate and elapsed >= 0.5:
            self._execute_refresh_and_render()
        else:
            delay_ms = 500 if not immediate else max(50, int((0.5 - elapsed) * 1000))
            self._pending_render_job = self.after(delay_ms, self._on_scheduled_render)

    def _on_scheduled_render(self):
        self._pending_render_job = None
        self._execute_refresh_and_render()

    def _execute_refresh_and_render(self):
        self._last_render_time = time.time()
        self.refresh_file_list()

    def refresh_file_list(self):
        """
        Scans source directory based on recursive toggle, file type, search query, and content query.
        Regenerates high-performance ttk.Treeview with all matching files checked by default.
        """
        self._last_render_time = time.time()
        path = self.entry_folder.get().strip()
        if not path or not os.path.isdir(path):
            path = self.target_dir

        if not os.path.isdir(path):
            self.lbl_status.configure(text=f"Invalid folder: {path}", text_color="red")
            return

        self.target_dir = os.path.normpath(path)
        sel_type = self.type_var.get()
        custom_ext = self.entry_custom.get().strip() if sel_type == "Custom" else None
        is_recursive = self.var_recursive.get()
        search_query = self.entry_search.get().strip() if hasattr(self, "entry_search") else ""
        contains_query = getattr(self, "active_contains_query", "")

        self.scanned_candidates = collect_files_for_aggregation(
            target_dir=self.target_dir,
            file_type=sel_type,
            custom_ext=custom_ext,
            recursive=is_recursive,
            search_query=search_query,
            contains_query=contains_query
        )

        current_context = (
            normalize_path_key(self.target_dir),
            sel_type,
            custom_ext or "",
            is_recursive,
            search_query,
            contains_query,
        )
        same_context = (self._last_scan_context == current_context)
        preserved_selected = (
            {path for path, var in self.checkbox_vars.items() if var.get()}
            if same_context else None
        )
        self._last_scan_context = current_context

        self._render_tree_view(preserve_tree_state=same_context, selected_paths=preserved_selected)

    def _build_folder_tree(self, candidates: List[Dict[str, Any]]) -> FolderNode:
        root = FolderNode(name="Root", rel_path="", is_root=True)
        for item in candidates:
            rel = item["rel_path"].replace("\\", "/")
            parts = rel.split("/")
            if len(parts) == 1:
                root.files.append(item)
            else:
                curr = root
                folder_parts = parts[:-1]
                curr_path = ""
                for p in folder_parts:
                    curr_path = f"{curr_path}/{p}" if curr_path else p
                    if p not in curr.subfolders:
                        child = FolderNode(name=p, rel_path=curr_path)
                        child.parent = curr
                        curr.subfolders[p] = child
                    curr = curr.subfolders[p]
                curr.files.append(item)

        def _calc_counts(node: FolderNode) -> int:
            total = len(node.files)
            for sub in node.subfolders.values():
                total += _calc_counts(sub)
            node.total_file_count = total
            return total

        _calc_counts(root)
        return root

    def _get_tree_folder_states(self) -> Dict[str, bool]:
        """Returns a mapping of folder rel_path to its open/collapsed state (True=expanded, False=collapsed)."""
        states: Dict[str, bool] = {}

        def _traverse(item_id: str):
            vals = self.tree.item(item_id, "values")
            if vals and len(vals) >= 2 and vals[1] == "folder":
                folder_key = str(vals[0])
                states[folder_key] = bool(self.tree.item(item_id, "open"))
            for ch in self.tree.get_children(item_id):
                _traverse(ch)

        for root_id in self.tree.get_children():
            _traverse(root_id)

        return states

    def _render_tree_view(
        self,
        excluded_paths: Optional[Set[str]] = None,
        preserve_tree_state: bool = True,
        selected_paths: Optional[Set[str]] = None
    ):
        """
        Renders the hierarchical collapsible folder tree directly into ttk.Treeview.
        Render capping is completely removed; ttk.Treeview handles thousands of items instantly.
        Preserves folder open/collapsed states and scroll position if preserve_tree_state is True.
        When selected_paths is provided (opt-in), only those paths are checked; newly created
        or externally modified files are left unchecked instead of being auto-selected.
        """
        if excluded_paths is None:
            excluded_paths = set()

        selected_norm_set: Optional[Set[str]] = (
            {normalize_path_key(p) for p in selected_paths}
            if selected_paths is not None else None
        )

        folder_states: Dict[str, bool] = {}
        saved_yview = None
        if preserve_tree_state and self.tree.get_children():
            folder_states = self._get_tree_folder_states()
            try:
                saved_yview = self.tree.yview()
            except Exception:
                saved_yview = None

        self.tree.delete(*self.tree.get_children())
        self.checkbox_vars.clear()
        self.all_folder_nodes.clear()

        if not self.scanned_candidates:
            self._update_selection_counter(0, 0)
            self._show_preview_text("[No files found for aggregation]")
            search_val = self.entry_search.get().strip() if hasattr(self, "entry_search") else ""
            if getattr(self, "active_contains_query", ""):
                self.lbl_status.configure(
                    text=f"No files containing '{self.active_contains_query}' found.",
                    text_color="yellow"
                )
            elif search_val:
                self.lbl_status.configure(
                    text=f"No files matching '{search_val}' found.",
                    text_color="yellow"
                )
            else:
                self.lbl_status.configure(text="No matching files found.", text_color="gray70")
            return

        self.root_folder_node = self._build_folder_tree(self.scanned_candidates)

        # 1. Render root files group if any
        if self.root_folder_node.files:
            is_root_open = folder_states.get(".", True)
            root_files_id = self.tree.insert(
                "",
                "end",
                text=f"☑ 📁 [Root Files]/  ({len(self.root_folder_node.files)} files)",
                values=(".", "folder"),
                open=is_root_open
            )
            root_files_node = FolderNode(name="[Root Files]", rel_path=".")
            root_files_node.tree_id = root_files_id
            root_files_node.files = self.root_folder_node.files
            root_files_node.total_file_count = len(self.root_folder_node.files)
            root_files_node.is_expanded = is_root_open
            self.all_folder_nodes.append(root_files_node)

            for item in self.root_folder_node.files:
                full_path = item["full_path"]
                if selected_norm_set is not None:
                    is_checked = (normalize_path_key(full_path) in selected_norm_set)
                else:
                    is_checked = (full_path not in excluded_paths)
                self.checkbox_vars[full_path] = ctk.BooleanVar(value=is_checked)
                char = "☑" if is_checked else "☐"
                size_label = item.get("size_str") or format_size(item["size"])
                self.tree.insert(
                    root_files_id,
                    "end",
                    text=f"{char} {item['name']}  ({size_label})",
                    values=(full_path, "file")
                )

        # 2. Render subfolders recursively
        def _insert_folder(parent_tree_id: str, node: FolderNode):
            self.all_folder_nodes.append(node)
            is_folder_open = folder_states.get(node.rel_path, True)
            folder_id = self.tree.insert(
                parent_tree_id,
                "end",
                text=f"☑ 📁 {node.name}/  ({node.total_file_count} files)",
                values=(node.rel_path, "folder"),
                open=is_folder_open
            )
            node.tree_id = folder_id
            node.is_expanded = is_folder_open

            for item in node.files:
                full_path = item["full_path"]
                if selected_norm_set is not None:
                    is_checked = (normalize_path_key(full_path) in selected_norm_set)
                else:
                    is_checked = (full_path not in excluded_paths)
                self.checkbox_vars[full_path] = ctk.BooleanVar(value=is_checked)
                char = "☑" if is_checked else "☐"
                size_label = item.get("size_str") or format_size(item["size"])
                self.tree.insert(
                    folder_id,
                    "end",
                    text=f"{char} {item['name']}  ({size_label})",
                    values=(full_path, "file")
                )

            for sub_name in sorted(node.subfolders.keys()):
                _insert_folder(folder_id, node.subfolders[sub_name])

        for sub_name in sorted(self.root_folder_node.subfolders.keys()):
            _insert_folder("", self.root_folder_node.subfolders[sub_name])

        # 3. Synchronize folder checkboxes if excluded_paths or selected_paths was provided
        if excluded_paths or selected_norm_set is not None:
            def _sync_folders(item_id):
                children = self.tree.get_children(item_id)
                if not children:
                    return
                for ch in children:
                    _sync_folders(ch)
                all_checked = all(self.tree.item(ch, "text").startswith("☑") for ch in children)
                char = "☑" if all_checked else "☐"
                txt = self.tree.item(item_id, "text")
                if txt.startswith("☑") or txt.startswith("☐"):
                    self.tree.item(item_id, text=char + txt[1:])

            for root_id in self.tree.get_children():
                _sync_folders(root_id)

        # 4. Restore scroll position if saved
        if saved_yview and len(saved_yview) == 2:
            try:
                self.tree.yview_moveto(saved_yview[0])
            except Exception:
                pass

        total_scanned = len(self.scanned_candidates)
        selected = sum(1 for v in self.checkbox_vars.values() if v.get())
        if not self.has_aggregated:
            self.btn_create.configure(
                state="normal",
                text=f"Create Aggregate ({selected})",
                fg_color="#28a745",
                hover_color="#218838"
            )
        else:
            self.btn_create.configure(
                state="normal",
                text=f"🔄 Regenerate ({selected})",
                fg_color="#1f6aa5",
                hover_color="#144870"
            )
        self._update_selection_counter(selected, total_scanned)
        search_val = self.entry_search.get().strip() if hasattr(self, "entry_search") else ""
        search_info = f" | Search: '{search_val}'" if search_val else ""
        contains_info = f" | Contains: '{self.active_contains_query}'" if getattr(self, "active_contains_query", "") else ""
        self.lbl_status.configure(
            text=f"Found {total_scanned} files (Recursive: {'Yes' if self.var_recursive.get() else 'No'}{search_info}{contains_info}).",
            text_color="gray80"
        )
        if not self.has_aggregated:
            self._show_ready_summary()

    def _on_tree_click(self, event):
        """
        Handles single-click toggle on Treeview items with bidirectional cascading.
        Clicking the expand/collapse indicator does not toggle checkboxes.
        """
        element = self.tree.identify_element(event.x, event.y)
        if element == "Treeitem.indicator":
            return

        item_id = self.tree.identify_row(event.y)
        if not item_id:
            return

        self._toggle_tree_item(item_id)

    def _toggle_tree_item(self, item_id: str):
        """Toggles check state of item_id and cascades down descendants and up ancestors."""
        current_text = self.tree.item(item_id, "text")
        if not current_text:
            return

        if current_text.startswith("☑"):
            new_check = False
            new_char = "☐"
        elif current_text.startswith("☐"):
            new_check = True
            new_char = "☑"
        else:
            return

        # 1. Swap current node text
        new_text = new_char + current_text[1:]
        self.tree.item(item_id, text=new_text)

        # 2. Update self.checkbox_vars if file
        vals = self.tree.item(item_id, "values")
        if vals and len(vals) >= 2:
            target_path, item_type = vals[0], vals[1]
            if item_type == "file":
                if target_path in self.checkbox_vars:
                    self.checkbox_vars[target_path].set(new_check)
                if not self.has_aggregated:
                    self.preview_file(target_path)

        # 3. Cascade Down: recursively update all descendants
        def _cascade_down(node_id: str, state: bool):
            ch_char = "☑" if state else "☐"
            for child_id in self.tree.get_children(node_id):
                txt = self.tree.item(child_id, "text")
                if txt.startswith("☑") or txt.startswith("☐"):
                    self.tree.item(child_id, text=ch_char + txt[1:])
                cvals = self.tree.item(child_id, "values")
                if cvals and len(cvals) >= 2:
                    c_path, c_type = cvals[0], cvals[1]
                    if c_type == "file" and c_path in self.checkbox_vars:
                        self.checkbox_vars[c_path].set(state)
                _cascade_down(child_id, state)

        _cascade_down(item_id, new_check)

        # 4. Cascade Up: update parent states
        curr_parent = self.tree.parent(item_id)
        while curr_parent:
            children = self.tree.get_children(curr_parent)
            all_checked = all(self.tree.item(ch, "text").startswith("☑") for ch in children)
            p_char = "☑" if all_checked else "☐"
            pt = self.tree.item(curr_parent, "text")
            if pt.startswith("☑") or pt.startswith("☐"):
                self.tree.item(curr_parent, text=p_char + pt[1:])
            curr_parent = self.tree.parent(curr_parent)

        self._update_counter_from_vars()

    def _on_tree_double_click(self, event):
        """Double clicking a file item opens its code preview."""
        item_id = self.tree.identify_row(event.y)
        if not item_id:
            return
        vals = self.tree.item(item_id, "values")
        if vals and len(vals) >= 2 and vals[1] == "file":
            self.preview_file(vals[0])

    def collapse_all_folders(self):
        """Collapses all folder nodes in the Treeview."""
        def _collapse(item_id):
            self.tree.item(item_id, open=False)
            for ch in self.tree.get_children(item_id):
                _collapse(ch)

        for root_id in self.tree.get_children():
            _collapse(root_id)

    def expand_all_folders(self):
        """Expands all folder nodes in the Treeview."""
        def _expand(item_id):
            self.tree.item(item_id, open=True)
            for ch in self.tree.get_children(item_id):
                _expand(ch)

        for root_id in self.tree.get_children():
            _expand(root_id)

    def select_all(self):
        """Selects all candidate files and marks all tree nodes ☑."""
        for var in self.checkbox_vars.values():
            var.set(True)

        def _set_all(item_id):
            txt = self.tree.item(item_id, "text")
            if txt.startswith("☐"):
                self.tree.item(item_id, text="☑" + txt[1:])
            for ch in self.tree.get_children(item_id):
                _set_all(ch)

        for root_id in self.tree.get_children():
            _set_all(root_id)

        self._update_counter_from_vars()

    def deselect_all(self):
        """Deselects all candidate files and marks all tree nodes ☐."""
        for var in self.checkbox_vars.values():
            var.set(False)

        def _set_none(item_id):
            txt = self.tree.item(item_id, "text")
            if txt.startswith("☑"):
                self.tree.item(item_id, text="☐" + txt[1:])
            for ch in self.tree.get_children(item_id):
                _set_none(ch)

        for root_id in self.tree.get_children():
            _set_none(root_id)

        self._update_counter_from_vars()

    def invert_selection(self):
        """Inverts all file selections and recomputes folder check states."""
        for var in self.checkbox_vars.values():
            var.set(not var.get())

        def _invert_files(item_id):
            vals = self.tree.item(item_id, "values")
            txt = self.tree.item(item_id, "text")
            if vals and len(vals) >= 2 and vals[1] == "file":
                new_char = "☐" if txt.startswith("☑") else "☑"
                self.tree.item(item_id, text=new_char + txt[1:])
            for ch in self.tree.get_children(item_id):
                _invert_files(ch)

        for root_id in self.tree.get_children():
            _invert_files(root_id)

        def _update_folder_state(item_id):
            children = self.tree.get_children(item_id)
            if not children:
                return
            for ch in children:
                _update_folder_state(ch)
            all_checked = all(self.tree.item(ch, "text").startswith("☑") for ch in children)
            txt = self.tree.item(item_id, "text")
            if txt.startswith("☑") or txt.startswith("☐"):
                char = "☑" if all_checked else "☐"
                self.tree.item(item_id, text=char + txt[1:])

        for root_id in self.tree.get_children():
            _update_folder_state(root_id)

        self._update_counter_from_vars()

    def preview_file(self, file_path: str):
        """Safely previews the chosen file in the right-hand inspection textbox."""
        if not os.path.isfile(file_path):
            return
        self.active_preview_path = file_path
        try:
            content = read_file_preview(file_path, max_lines=500)
            size_str = format_size(os.path.getsize(file_path))
            self.lbl_preview_title.configure(text=f"Preview: {os.path.basename(file_path)}")
            self.lbl_preview_meta.configure(text=f"{size_str}")
            self._show_preview_text(content)
        except Exception as e:
            self._show_preview_text(f"[Unable to read preview: {e}]")

    def _update_counter_from_vars(self):
        selected_count = sum(1 for v in self.checkbox_vars.values() if v.get())
        total_count = len(self.scanned_candidates)
        self._update_selection_counter(selected_count, total_count)
        if not self.has_aggregated:
            self.lbl_preview_meta.configure(text=f"{selected_count} / {total_count} files selected")

    def _update_selection_counter(self, selected: int, total: int):
        self.lbl_checklist_title.configure(text=f"Files to Aggregate ({selected}/{total} selected)")
        if self.has_aggregated:
            self.btn_create.configure(text=f"🔄 Regenerate ({selected})")
        else:
            self.btn_create.configure(text=f"Create Aggregate ({selected})")

    def _copy_preview_content(self):
        """Copies the entire report or preview directly to the system clipboard."""
        try:
            if self.last_generated_report and os.path.isfile(self.last_generated_report):
                with open(self.last_generated_report, "r", encoding="utf-8", errors="replace") as f:
                    full_text = f.read()
                copy_to_clipboard(self, full_text)
                del full_text
                import gc
                gc.collect()
            else:
                text_to_copy = self.txt_preview.get("1.0", "end-1c")
                if text_to_copy:
                    copy_to_clipboard(self, text_to_copy)

            original_text = self.btn_copy_preview.cget("text")
            self.btn_copy_preview.configure(text="✓ Copied!", fg_color="#27ae60")
            self.after(2000, lambda: self.btn_copy_preview.configure(text=original_text, fg_color="#2c3e50"))
        except Exception as e:
            self.lbl_status.configure(text=f"Copy error: {e}", text_color="red")

    def _show_ready_summary(self):
        """Displays readiness status summary without preloading file contents."""
        total = len(self.scanned_candidates)
        selected = sum(1 for v in self.checkbox_vars.values() if v.get())
        rec_str = "Enabled" if self.var_recursive.get() else "Disabled"
        contains_str = f"'{self.active_contains_query}'" if getattr(self, "active_contains_query", "") else "None"
        text = (
            "DOCU AGGREGATE WORKSPACE READY\n"
            f"{'=' * 60}\n"
            f"Source Folder:      {self.target_dir}\n"
            f"Candidate Files:    {total} found ({selected} selected)\n"
            f"Filter Selection:   {self.type_var.get()}\n"
            f"Content Filter:     {contains_str}\n"
            f"Recursive Scan:     {rec_str}\n"
            f"Destination Folder: {self.output_dir}\n"
            f"{'=' * 60}\n\n"
            "Ready to compile files. Click 'Create Aggregate' to generate report.\n"
            "File contents will be streamed directly from disk during aggregation."
        )
        self.lbl_preview_title.configure(text="Aggregation Ready")
        self.lbl_preview_meta.configure(text=f"{selected} / {total} files selected")
        self._show_preview_text(text)

    def _show_preview_text(self, text: str):
        self.txt_preview.configure(state="normal")
        self.txt_preview.delete("1.0", "end")
        self.txt_preview.insert("1.0", text)
        self.txt_preview.configure(state="disabled")

    def _execute_aggregation(self):
        """Compiles selected files into a unified aggregate report with zero caching."""
        selected_paths = {path for path, var in self.checkbox_vars.items() if var.get()}

        sel_type = self.type_var.get()
        custom_ext = self.entry_custom.get().strip() if sel_type == "Custom" else None
        is_recursive = self.var_recursive.get()
        search_query = self.entry_search.get().strip() if hasattr(self, "entry_search") else ""
        contains_query = getattr(self, "active_contains_query", "")

        fresh_candidates = collect_files_for_aggregation(
            target_dir=self.target_dir,
            file_type=sel_type,
            custom_ext=custom_ext,
            recursive=is_recursive,
            search_query=search_query,
            contains_query=contains_query
        )

        fresh_path_set = {f["full_path"] for f in fresh_candidates}
        current_path_set = set(self.checkbox_vars.keys())

        if fresh_path_set != current_path_set:
            self.scanned_candidates = fresh_candidates
            self._render_tree_view(preserve_tree_state=True, selected_paths=selected_paths)
        else:
            # Candidate file set on disk is identical; update metadata without disturbing Treeview
            self.scanned_candidates = fresh_candidates

        selected_items = [
            it for it in self.scanned_candidates
            if self.checkbox_vars.get(it["full_path"]) and self.checkbox_vars[it["full_path"]].get()
        ]

        if not selected_items:
            self.lbl_status.configure(text="No files selected! Please check at least one file.", text_color="yellow")
            return

        action_label = "Regenerating..." if self.has_aggregated else "Aggregating..."
        self.btn_create.configure(state="disabled", text=action_label)
        self.lbl_status.configure(text="Scanning disk and generating aggregate file...", text_color="cyan")
        self.update()

        try:
            result = create_aggregate_file(
                target_dir=self.target_dir,
                file_type=sel_type,
                output_dir=self.output_dir,
                selected_files=selected_items,
                recursive=self.var_recursive.get()
            )

            created_path = result["output_path"]
            self.last_generated_report = created_path
            self.has_aggregated = True
            timestamp_str = datetime.datetime.now().strftime("%H:%M:%S")
            msg = f"Done ({timestamp_str})! Created {result['output_filename']} ({result['total_files']} files, {result['total_lines']} lines)"
            self.lbl_status.configure(text=msg, text_color="#4cd137")

            self.btn_create.configure(
                state="normal",
                text=f"🔄 Regenerate ({result['total_files']})",
                fg_color="#1f6aa5",
                hover_color="#144870"
            )
            self.btn_open_folder.pack(side="left", padx=12, pady=8)

            # Cap preview lines at 10,000 to protect RAM
            MAX_PREVIEW_LINES = 10000
            total_lines = result["total_lines"]
            if total_lines <= MAX_PREVIEW_LINES:
                preview_content = read_file_preview(created_path, max_lines=None)
            else:
                preview_content = read_file_preview(created_path, max_lines=MAX_PREVIEW_LINES)
                preview_content += (
                    f"\n\n[... Preview capped at {MAX_PREVIEW_LINES:,} lines to preserve RAM "
                    f"({total_lines:,} lines total, {result['file_size']/1024:.1f} KB). "
                    "Use '📋 Copy All' to copy full report to clipboard or '📂 Open Reports' to view in editor.]"
                )

            self.lbl_preview_title.configure(text=f"Report: {result['output_filename']}")
            self.lbl_preview_meta.configure(text=f"{result['total_lines']} lines | {result['file_size']/1024:.1f} KB")
            self._show_preview_text(preview_content)

            del preview_content
            del selected_items
            import gc
            gc.collect()

            if self.on_success_callback:
                self.on_success_callback(created_path)

        except Exception as e:
            self.lbl_status.configure(text=f"Error: {e}", text_color="red")
            self.btn_create.configure(
                state="normal",
                text="🔄 Regenerate" if self.has_aggregated else "Create Aggregate",
                fg_color="#1f6aa5" if self.has_aggregated else "#28a745",
                hover_color="#144870" if self.has_aggregated else "#218838"
            )

    def _open_reports_folder(self):
        os.makedirs(self.output_dir, exist_ok=True)
        if os.path.exists(self.output_dir):
            try:
                open_in_file_manager(self.output_dir)
            except Exception as e:
                self.lbl_status.configure(text=f"Could not open reports folder: {e}", text_color="red")

    def destroy(self):
        """Clean disposal of jobs, references, and caches on window close."""
        if self._pending_render_job is not None:
            try:
                self.after_cancel(self._pending_render_job)
            except Exception:
                pass
            self._pending_render_job = None
        self.checkbox_vars.clear()
        self.scanned_candidates.clear()
        self.active_contains_query = ""
        try:
            self.txt_preview.delete("1.0", "end")
        except Exception:
            pass
        super().destroy()
        import gc
        gc.collect()
