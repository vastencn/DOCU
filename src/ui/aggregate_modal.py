import os
import time
import datetime
import subprocess
import customtkinter as ctk
from tkinter import filedialog
from typing import Optional, Callable, List, Dict, Any, Set
from src.utils.aggregator import (
    collect_files_for_aggregation,
    create_aggregate_file,
    generate_tree_map
)
from src.utils.file_scanner import read_file_preview, format_size

class FolderNode:
    def __init__(self, name: str, rel_path: str, is_root: bool = False):
        self.name = name
        self.rel_path = rel_path
        self.is_root = is_root
        self.subfolders: Dict[str, "FolderNode"] = {}
        self.files: List[Dict[str, Any]] = []
        self.total_file_count: int = 0
        self.var: Optional[ctk.BooleanVar] = None
        self.btn_toggle: Optional[ctk.CTkButton] = None
        self.chk_folder: Optional[ctk.CTkCheckBox] = None
        self.children_frame: Optional[ctk.CTkFrame] = None
        self.is_expanded: bool = True
        self.parent: Optional["FolderNode"] = None

class AggregateModal(ctk.CTkToplevel):
    def __init__(self, parent, target_dir: str, on_success_callback: Optional[Callable[[str], None]] = None):
        super().__init__(parent)

        self.target_dir = os.path.abspath(target_dir) if os.path.exists(target_dir) else r"E:\DOCU"
        self.on_success_callback = on_success_callback
        self.output_dir = r"E:\DOCU\Reports"

        self.scanned_candidates: List[Dict[str, Any]] = []
        self.checkbox_vars: Dict[str, ctk.BooleanVar] = {}
        self.all_folder_nodes: List[FolderNode] = []
        self.root_folder_node: Optional[FolderNode] = None
        self.active_preview_path: str = ""
        self.has_aggregated: bool = False
        self.last_generated_report: Optional[str] = None

        # Rate limiting and render throttling (max twice per second / 500ms)
        self._last_render_time: float = 0.0
        self._pending_render_job = None

        # Window settings
        self.title("DOCU — Create Folder Aggregate")
        self.geometry("1020x680")
        self.minsize(850, 520)

        # Modal behavior
        self.transient(parent)
        self.grab_set()

        self._build_ui()
        self.refresh_file_list()
        self.after(100, self.lift)

    def _build_ui(self):
        # 1. Top Controls: Folder Selector, Browse, Recursive, File Types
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

        # Recursive Checkbox (Checked by default)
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

        # Search filter entry
        lbl_search = ctk.CTkLabel(row2, text="Search:", font=ctk.CTkFont(size=12))
        lbl_search.pack(side="left", padx=(0, 6))

        self.entry_search = ctk.CTkEntry(row2, placeholder_text="Filter filenames...", width=140)
        self.entry_search.pack(side="left", padx=(0, 8))
        self.entry_search.bind("<KeyRelease>", lambda e: self.schedule_refresh_file_list())

        # 2. Main Body Split: Left = Checklist, Right = Preview & Inspection
        body_frame = ctk.CTkFrame(self, fg_color="transparent")
        body_frame.pack(fill="both", expand=True, padx=12, pady=6)

        # Left: Scrollable Checklist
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

        self.file_scroll_frame = ctk.CTkScrollableFrame(left_box, label_text="Collapsible Folder Tree (Uncheck to Exclude)", corner_radius=6)
        self.file_scroll_frame.pack(fill="both", expand=True, padx=8, pady=(4, 8))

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
            text="Click any item on left to preview",
            font=ctk.CTkFont(size=11),
            text_color="gray60"
        )
        self.lbl_preview_meta.pack(side="right")

        self.txt_preview = ctk.CTkTextbox(right_box, font=ctk.CTkFont(family="Consolas", size=11), wrap="none")
        self.txt_preview.pack(fill="both", expand=True, padx=10, pady=(4, 8))
        self.txt_preview.insert("1.0", "Checklist shows files that will be combined into the final report.\nUncheck files you want to exclude.")
        self.txt_preview.configure(state="disabled")

        # 3. Footer Bar: Status, Cancel, Create Aggregate
        footer = ctk.CTkFrame(self, corner_radius=8)
        footer.pack(fill="x", padx=12, pady=(6, 12))

        self.lbl_status = ctk.CTkLabel(
            footer,
            text="Ready.",
            font=ctk.CTkFont(size=12),
            text_color="gray70"
        )
        self.lbl_status.pack(side="left", padx=12, pady=8)

        self.btn_cancel = ctk.CTkButton(
            footer,
            text="Cancel",
            width=80,
            fg_color="gray30",
            hover_color="gray40",
            command=self.destroy
        )
        self.btn_cancel.pack(side="right", padx=(6, 12), pady=8)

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
        # Hidden until success

    def _browse_folder(self):
        """Browse to select a new folder right from within the aggregate modal."""
        chosen = filedialog.askdirectory(initialdir=self.target_dir, title="Select Folder to Aggregate")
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

    def schedule_refresh_file_list(self, immediate: bool = False):
        """
        Limits rendering of the tree view to at most twice per second (500ms debounce/throttle).
        Keyboard and filter updates are debounced by 500ms to keep the UI fluid and prevent freezes.
        Explicit actions (like <Return> or Rescan) can request immediate execution.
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
        Scans target folder based on recursive toggle, file type, and optional search query.
        Regenerates collapsible folder checklist with all files checked by default (capped at MAX_WIDGETS=500).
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

        self.scanned_candidates = collect_files_for_aggregation(
            target_dir=self.target_dir,
            file_type=sel_type,
            custom_ext=custom_ext,
            recursive=is_recursive,
            search_query=search_query
        )

        self._render_tree_view()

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

    def _render_tree_view(self, excluded_paths: Optional[Set[str]] = None):
        """Renders the hierarchical collapsible folder tree into self.file_scroll_frame (capped at MAX_WIDGETS=500)."""
        if excluded_paths is None:
            excluded_paths = set()

        for w in self.file_scroll_frame.winfo_children():
            w.destroy()
        self.checkbox_vars.clear()
        self.all_folder_nodes.clear()

        if not self.scanned_candidates:
            lbl_empty = ctk.CTkLabel(self.file_scroll_frame, text="No matching files found.", text_color="gray50")
            lbl_empty.pack(pady=20)
            self._update_selection_counter(0, 0)
            self._show_preview_text("[No files found for aggregation]")
            return

        MAX_WIDGETS = 500
        display_candidates = self.scanned_candidates[:MAX_WIDGETS]

        self.root_folder_node = self._build_folder_tree(display_candidates)

        # 1. Render root files group if any
        if self.root_folder_node.files:
            root_files_node = FolderNode(name="[Root Files]", rel_path=".")
            root_files_node.files = self.root_folder_node.files
            root_files_node.total_file_count = len(self.root_folder_node.files)
            self._render_single_folder_node(
                self.file_scroll_frame,
                root_files_node,
                level=0,
                excluded_paths=excluded_paths
            )

        # 2. Render subfolders recursively
        for sub_name in sorted(self.root_folder_node.subfolders.keys()):
            self._render_single_folder_node(
                self.file_scroll_frame,
                self.root_folder_node.subfolders[sub_name],
                level=0,
                excluded_paths=excluded_paths
            )

        # 3. Synchronize all folder checkboxes based on initial excluded_paths
        for node in reversed(self.all_folder_nodes):
            self._update_folder_var_from_children(node)

        # 4. If capped, render warning label at the bottom of the scroll frame
        if len(self.scanned_candidates) > MAX_WIDGETS:
            remaining = len(self.scanned_candidates) - MAX_WIDGETS
            lbl_limit = ctk.CTkLabel(
                self.file_scroll_frame, 
                text=f"...and {remaining} more files.\nUse the search filter to narrow results.", 
                text_color="yellow"
            )
            lbl_limit.pack(pady=10)

        total_scanned = len(self.scanned_candidates)
        displayed_count = len(display_candidates)
        selected = sum(1 for v in self.checkbox_vars.values() if v.get())
        self.has_aggregated = False
        self.btn_create.configure(
            state="normal",
            text=f"Create Aggregate ({selected})",
            fg_color="#28a745",
            hover_color="#218838"
        )
        self._update_selection_counter(selected, total_scanned, displayed_count)
        if total_scanned > MAX_WIDGETS:
            self.lbl_status.configure(
                text=f"Found {total_scanned} files (showing first {displayed_count} | Recursive: {'Yes' if self.var_recursive.get() else 'No'}).",
                text_color="yellow"
            )
        else:
            self.lbl_status.configure(
                text=f"Found {total_scanned} files (Recursive: {'Yes' if self.var_recursive.get() else 'No'}).",
                text_color="gray80"
            )
        self._show_ready_summary()

    def _render_single_folder_node(
        self,
        parent_widget: Any,
        node: FolderNode,
        level: int = 0,
        excluded_paths: Optional[Set[str]] = None
    ):
        if excluded_paths is None:
            excluded_paths = set()

        container = ctk.CTkFrame(parent_widget, fg_color="transparent")
        container.pack(fill="x", anchor="w", pady=(2, 2))

        # Folder Header Row
        header_frame = ctk.CTkFrame(container, fg_color="transparent")
        header_frame.pack(fill="x", anchor="w")

        # Collapse / Expand Button
        btn_toggle = ctk.CTkButton(
            header_frame,
            text="▼",
            width=22,
            height=22,
            font=ctk.CTkFont(size=9, weight="bold"),
            fg_color="gray30",
            hover_color="gray40",
            command=lambda n=node: self._toggle_folder_collapse(n)
        )
        btn_toggle.pack(side="left", padx=(0, 4))
        node.btn_toggle = btn_toggle

        # Folder Checkbox
        folder_var = ctk.BooleanVar(value=True)
        node.var = folder_var
        chk_folder = ctk.CTkCheckBox(
            header_frame,
            text=f"📁 {node.name}/  ({node.total_file_count} files)",
            variable=folder_var,
            font=ctk.CTkFont(size=11, weight="bold"),
            command=lambda n=node: self._on_folder_checkbox_toggled(n)
        )
        chk_folder.pack(side="left", fill="x", expand=True)
        node.chk_folder = chk_folder

        # Children Frame (contains files and subfolders)
        children_frame = ctk.CTkFrame(container, fg_color="transparent")
        children_frame.pack(fill="x", expand=True, padx=(18, 0), pady=(1, 2))
        node.children_frame = children_frame
        node.is_expanded = True
        self.all_folder_nodes.append(node)

        # 1. Render files directly inside this folder
        for item in node.files:
            full_path = item["full_path"]
            is_checked = (full_path not in excluded_paths)
            file_var = ctk.BooleanVar(value=is_checked)
            self.checkbox_vars[full_path] = file_var

            size_label = item.get("size_str") or format_size(item["size"])
            file_chk = ctk.CTkCheckBox(
                children_frame,
                text=f"{item['name']}  ({size_label})",
                variable=file_var,
                command=lambda n=node: self._on_file_checkbox_toggled(n),
                font=ctk.CTkFont(size=11)
            )
            file_chk.pack(fill="x", anchor="w", pady=1, padx=4)

        # 2. Render subfolders recursively
        for sub_name in sorted(node.subfolders.keys()):
            child_node = node.subfolders[sub_name]
            child_node.parent = node
            self._render_single_folder_node(
                children_frame,
                child_node,
                level=level + 1,
                excluded_paths=excluded_paths
            )

    def _toggle_folder_collapse(self, node: FolderNode):
        if node.is_expanded:
            if node.children_frame:
                node.children_frame.pack_forget()
            node.is_expanded = False
            if node.btn_toggle:
                node.btn_toggle.configure(text="▶")
        else:
            if node.children_frame:
                node.children_frame.pack(fill="x", expand=True, padx=(18, 0), pady=(1, 2))
            node.is_expanded = True
            if node.btn_toggle:
                node.btn_toggle.configure(text="▼")

    def collapse_all_folders(self):
        """Collapses all folder tree nodes."""
        for node in self.all_folder_nodes:
            if node.is_expanded and node.children_frame:
                node.children_frame.pack_forget()
                node.is_expanded = False
                if node.btn_toggle:
                    node.btn_toggle.configure(text="▶")

    def expand_all_folders(self):
        """Expands all folder tree nodes."""
        for node in self.all_folder_nodes:
            if not node.is_expanded and node.children_frame:
                node.children_frame.pack(fill="x", expand=True, padx=(18, 0), pady=(1, 2))
                node.is_expanded = True
                if node.btn_toggle:
                    node.btn_toggle.configure(text="▼")

    def _on_folder_checkbox_toggled(self, node: FolderNode):
        """When a folder checkbox is checked or unchecked, recursively set all of that folder."""
        new_val = node.var.get() if node.var else True

        def _set_descendants(curr: FolderNode):
            if curr.var:
                curr.var.set(new_val)
            for f in curr.files:
                var = self.checkbox_vars.get(f["full_path"])
                if var:
                    var.set(new_val)
            for sub in curr.subfolders.values():
                _set_descendants(sub)

        _set_descendants(node)
        self._update_ancestors(node.parent)
        self._update_counter_from_vars()

    def _on_file_checkbox_toggled(self, parent_node: FolderNode):
        """When an individual file checkbox is toggled, update parent and ancestors."""
        self._update_ancestors(parent_node)
        self._update_counter_from_vars()

    def _update_folder_var_from_children(self, node: FolderNode):
        all_checked = True
        for f in node.files:
            var = self.checkbox_vars.get(f["full_path"])
            if not var or not var.get():
                all_checked = False
                break
        if all_checked:
            for sub in node.subfolders.values():
                if sub.var and not sub.var.get():
                    all_checked = False
                    break
        if node.var:
            node.var.set(all_checked)

    def _update_ancestors(self, node: Optional[FolderNode]):
        curr = node
        while curr:
            self._update_folder_var_from_children(curr)
            curr = curr.parent

    def _update_counter_from_vars(self):
        selected_count = sum(1 for v in self.checkbox_vars.values() if v.get())
        total_count = len(self.scanned_candidates)
        displayed_count = min(len(self.scanned_candidates), 500)
        self._update_selection_counter(selected_count, total_count, displayed_count)
        if not self.has_aggregated:
            if total_count > 500:
                self.lbl_preview_meta.configure(text=f"{selected_count} / {displayed_count} shown ({total_count} total)")
            else:
                self.lbl_preview_meta.configure(text=f"{selected_count} / {total_count} files selected")

    def _update_selection_counter(self, selected: int, total: int, displayed: Optional[int] = None):
        if displayed is not None and total > displayed:
            self.lbl_checklist_title.configure(text=f"Files to Aggregate ({selected}/{displayed} shown)")
        else:
            self.lbl_checklist_title.configure(text=f"Files to Aggregate ({selected}/{total} selected)")
        if self.has_aggregated:
            self.btn_create.configure(text=f"🔄 Regenerate ({selected})")
        else:
            self.btn_create.configure(text=f"Create Aggregate ({selected})")

    def select_all(self):
        for var in self.checkbox_vars.values():
            var.set(True)
        for node in self.all_folder_nodes:
            if node.var:
                node.var.set(True)
        self._update_counter_from_vars()

    def deselect_all(self):
        for var in self.checkbox_vars.values():
            var.set(False)
        for node in self.all_folder_nodes:
            if node.var:
                node.var.set(False)
        self._update_counter_from_vars()

    def invert_selection(self):
        for var in self.checkbox_vars.values():
            var.set(not var.get())
        for node in reversed(self.all_folder_nodes):
            self._update_folder_var_from_children(node)
        self._update_counter_from_vars()

    def _copy_preview_content(self):
        """Copies the entire report directly from disk to the Windows clipboard without keeping strings in RAM."""
        try:
            if self.last_generated_report and os.path.isfile(self.last_generated_report):
                with open(self.last_generated_report, "r", encoding="utf-8", errors="replace") as f:
                    full_text = f.read()
                self.clipboard_clear()
                self.clipboard_append(full_text)
                del full_text
                import gc
                gc.collect()
            else:
                text_to_copy = self.txt_preview.get("1.0", "end-1c")
                if text_to_copy:
                    self.clipboard_clear()
                    self.clipboard_append(text_to_copy)

            original_text = self.btn_copy_preview.cget("text")
            self.btn_copy_preview.configure(text="✓ Copied!", fg_color="#27ae60")
            self.after(2000, lambda: self.btn_copy_preview.configure(text=original_text, fg_color="#2c3e50"))
        except Exception as e:
            self.lbl_status.configure(text=f"Copy error: {e}", text_color="red")

    def _show_ready_summary(self):
        """Displays lightweight readiness status without computing full tree map or loading files."""
        total = len(self.scanned_candidates)
        selected = sum(1 for v in self.checkbox_vars.values() if v.get())
        rec_str = "Enabled" if self.var_recursive.get() else "Disabled"
        text = (
            "DOCU AGGREGATE WORKSPACE READY\n"
            f"{'=' * 60}\n"
            f"Source Folder:      {self.target_dir}\n"
            f"Candidate Files:    {total} found ({selected} selected)\n"
            f"Filter Selection:   {self.type_var.get()}\n"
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
        # Capture any explicit file exclusions the user has made so far
        excluded_paths = {path for path, var in self.checkbox_vars.items() if not var.get()}
        
        # Fresh directory scan for candidates
        sel_type = self.type_var.get()
        custom_ext = self.entry_custom.get().strip() if sel_type == "Custom" else None
        is_recursive = self.var_recursive.get()
        search_query = self.entry_search.get().strip() if hasattr(self, "entry_search") else ""

        fresh_candidates = collect_files_for_aggregation(
            target_dir=self.target_dir,
            file_type=sel_type,
            custom_ext=custom_ext,
            recursive=is_recursive,
            search_query=search_query
        )

        fresh_paths = [f["full_path"] for f in fresh_candidates]
        current_paths = list(self.checkbox_vars.keys())

        # If candidate files changed on disk, update the checklist efficiently
        if fresh_paths != current_paths:
            self.scanned_candidates = fresh_candidates
            self._render_tree_view(excluded_paths=excluded_paths)
        else:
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
            sel_type = self.type_var.get()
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

            # Transform button into Regenerate button so user can click to fresh-scan and re-generate
            self.btn_create.configure(
                state="normal", 
                text=f"🔄 Regenerate ({result['total_files']})",
                fg_color="#1f6aa5",
                hover_color="#144870"
            )
            self.btn_open_folder.pack(side="left", padx=12, pady=8)

            # Preview report content safely (Cap at 10,000 lines if massive to protect RAM)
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

            # Explicit memory cleanup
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
        if os.path.exists(self.output_dir):
            os.startfile(self.output_dir)

    def destroy(self):
        """Disposes widgets and runs garbage collection on modal close."""
        if self._pending_render_job is not None:
            try:
                self.after_cancel(self._pending_render_job)
            except Exception:
                pass
            self._pending_render_job = None
        self.checkbox_vars.clear()
        self.scanned_candidates.clear()
        try:
            self.txt_preview.delete("1.0", "end")
        except Exception:
            pass
        super().destroy()
        import gc
        gc.collect()
