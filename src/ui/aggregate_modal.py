import os
import datetime
import subprocess
import customtkinter as ctk
from tkinter import filedialog
from typing import Optional, Callable, List, Dict, Any
from src.utils.aggregator import (
    collect_files_for_aggregation,
    create_aggregate_file,
    generate_tree_map
)
from src.utils.file_scanner import read_file_preview

class AggregateModal(ctk.CTkToplevel):
    def __init__(self, parent, target_dir: str, on_success_callback: Optional[Callable[[str], None]] = None):
        super().__init__(parent)

        self.target_dir = os.path.abspath(target_dir) if os.path.exists(target_dir) else r"E:\DOCU"
        self.on_success_callback = on_success_callback
        self.output_dir = r"E:\DOCU\Reports"

        self.scanned_candidates: List[Dict[str, Any]] = []
        self.checkbox_vars: Dict[str, ctk.BooleanVar] = {}
        self.active_preview_path: str = ""
        self.has_aggregated: bool = False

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
            command=self.refresh_file_list
        )
        btn_rescan.pack(side="left")

        # Row 2: Recursive Option & File Type Options
        row2 = ctk.CTkFrame(top_frame, fg_color="transparent")
        row2.pack(fill="x", padx=10, pady=(4, 8))

        # Recursive Checkbox (Checked by default)
        self.var_recursive = ctk.BooleanVar(value=True)
        self.chk_recursive = ctk.CTkCheckBox(
            row2,
            text="Include Recursive",
            variable=self.var_recursive,
            command=self.refresh_file_list,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.chk_recursive.pack(side="left", padx=(0, 16))

        # File type radio buttons
        lbl_types = ctk.CTkLabel(row2, text="Types:", font=ctk.CTkFont(size=12))
        lbl_types.pack(side="left", padx=(0, 6))

        self.type_var = ctk.StringVar(value="All")

        rb_all = ctk.CTkRadioButton(row2, text="All", variable=self.type_var, value="All", command=self.refresh_file_list)
        rb_all.pack(side="left", padx=(0, 10))

        rb_js = ctk.CTkRadioButton(row2, text="JS", variable=self.type_var, value="JS", command=self.refresh_file_list)
        rb_js.pack(side="left", padx=(0, 10))

        rb_json = ctk.CTkRadioButton(row2, text="JSON", variable=self.type_var, value="JSON", command=self.refresh_file_list)
        rb_json.pack(side="left", padx=(0, 10))

        rb_custom = ctk.CTkRadioButton(row2, text="Custom:", variable=self.type_var, value="Custom", command=self.refresh_file_list)
        rb_custom.pack(side="left", padx=(0, 6))

        self.entry_custom = ctk.CTkEntry(row2, placeholder_text=".py or .md", width=100)
        self.entry_custom.pack(side="left", padx=(0, 8))
        self.entry_custom.bind("<Return>", lambda e: self.refresh_file_list())

        # 2. Main Body Split: Left = Checklist, Right = Preview & Inspection
        body_frame = ctk.CTkFrame(self, fg_color="transparent")
        body_frame.pack(fill="both", expand=True, padx=12, pady=6)

        # Left: Scrollable Checklist
        left_box = ctk.CTkFrame(body_frame, width=500, corner_radius=8)
        left_box.pack(side="left", fill="both", expand=False, padx=(0, 6))
        left_box.pack_propagate(False)

        left_header = ctk.CTkFrame(left_box, fg_color="transparent")
        left_header.pack(fill="x", padx=8, pady=(8, 4))

        self.lbl_checklist_title = ctk.CTkLabel(
            left_header,
            text="Candidate Files",
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.lbl_checklist_title.pack(side="left")

        btn_invert = ctk.CTkButton(left_header, text="Invert", width=55, height=24, font=ctk.CTkFont(size=11), command=self.invert_selection)
        btn_invert.pack(side="right", padx=(4, 0))

        btn_none = ctk.CTkButton(left_header, text="None", width=50, height=24, font=ctk.CTkFont(size=11), command=self.deselect_all)
        btn_none.pack(side="right", padx=(4, 0))

        btn_all = ctk.CTkButton(left_header, text="All", width=45, height=24, font=ctk.CTkFont(size=11), command=self.select_all)
        btn_all.pack(side="right")

        self.file_scroll_frame = ctk.CTkScrollableFrame(left_box, label_text="Files to Aggregate (Uncheck to Exclude)", corner_radius=6)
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
            self.refresh_file_list()

    def _on_folder_entry_changed(self):
        path = self.entry_folder.get().strip()
        if os.path.isdir(path):
            self.target_dir = os.path.normpath(path)
            self.refresh_file_list()
        else:
            self.lbl_status.configure(text=f"Folder not found: {path}", text_color="red")

    def refresh_file_list(self):
        """
        Scans target folder based on recursive toggle and file type.
        Regenerates checklist with all matching files AUTO-CHECKED by default.
        """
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

        self.scanned_candidates = collect_files_for_aggregation(
            target_dir=self.target_dir,
            file_type=sel_type,
            custom_ext=custom_ext,
            recursive=is_recursive
        )

        # Clear existing checklist
        for w in self.file_scroll_frame.winfo_children():
            w.destroy()
        self.checkbox_vars.clear()

        if not self.scanned_candidates:
            lbl_empty = ctk.CTkLabel(self.file_scroll_frame, text="No matching files found.", text_color="gray50")
            lbl_empty.pack(pady=20)
            self._update_selection_counter(0, 0)
            self._show_preview_text("[No files found for aggregation]")
            return

        # Pack checkboxes - ALL CHECKED BY DEFAULT
        for item in self.scanned_candidates:
            full_path = item["full_path"]
            var = ctk.BooleanVar(value=True)  # Auto-checked
            self.checkbox_vars[full_path] = var

            item_frame = ctk.CTkFrame(self.file_scroll_frame, fg_color="transparent")
            item_frame.pack(fill="x", pady=2, padx=4)

            chk = ctk.CTkCheckBox(
                item_frame,
                text=item["rel_path"],
                variable=var,
                command=self._on_item_toggled,
                font=ctk.CTkFont(size=11)
            )
            chk.pack(side="left", fill="x", expand=True)

            btn_inspect = ctk.CTkButton(
                item_frame,
                text=f"{item['size'] / 1024:.1f} KB" if item['size'] >= 1024 else f"{item['size']} B",
                width=65,
                height=20,
                font=ctk.CTkFont(size=10),
                fg_color="gray25",
                hover_color="gray35",
                command=lambda p=full_path, it=item: self._inspect_file(p, it)
            )
            btn_inspect.pack(side="right", padx=(4, 0))

        total = len(self.scanned_candidates)
        self.has_aggregated = False
        self.btn_create.configure(
            state="normal",
            text=f"Create Aggregate ({total})",
            fg_color="#28a745",
            hover_color="#218838"
        )
        self._update_selection_counter(total, total)
        self.lbl_status.configure(
            text=f"Found {total} files (Recursive: {'Yes' if is_recursive else 'No'}). All checked.",
            text_color="gray80"
        )

        # Show initial summary in preview pane
        self._update_summary_preview()

    def _on_item_toggled(self):
        selected_count = sum(1 for v in self.checkbox_vars.values() if v.get())
        total_count = len(self.scanned_candidates)
        self._update_selection_counter(selected_count, total_count)
        self._update_summary_preview()

    def _update_selection_counter(self, selected: int, total: int):
        self.lbl_checklist_title.configure(text=f"Candidate Files ({selected}/{total} selected)")
        if self.has_aggregated:
            self.btn_create.configure(text=f"🔄 Regenerate ({selected})")
        else:
            self.btn_create.configure(text=f"Create Aggregate ({selected})")

    def _inspect_file(self, full_path: str, item: Dict[str, Any]):
        """Previews single clicked file."""
        self.active_preview_path = full_path
        self.lbl_preview_title.configure(text=f"Preview: {item['name']}")
        self.lbl_preview_meta.configure(text=f"Size: {item['size']} B | Rel: {item['rel_path']}")
        content = read_file_preview(full_path, max_lines=None)
        self._show_preview_text(content)

    def _copy_preview_content(self):
        """Copies the entire text currently displayed in txt_preview to the Windows clipboard."""
        text_to_copy = self.txt_preview.get("1.0", "end-1c")
        if text_to_copy:
            self.clipboard_clear()
            self.clipboard_append(text_to_copy)
            original_text = self.btn_copy_preview.cget("text")
            self.btn_copy_preview.configure(text="✓ Copied!", fg_color="#27ae60")
            self.after(2000, lambda: self.btn_copy_preview.configure(text=original_text, fg_color="#2c3e50"))

    def _update_summary_preview(self):
        """Displays summary of currently selected files and projected tree map."""
        selected_paths = [
            it["rel_path"] for it in self.scanned_candidates
            if self.checkbox_vars.get(it["full_path"]) and self.checkbox_vars[it["full_path"]].get()
        ]
        tree = generate_tree_map(self.target_dir, selected_paths)
        preview_text = f"PROJECTED AGGREGATE SUMMARY\n"
        preview_text += f"{'=' * 60}\n"
        preview_text += f"Target Folder: {self.target_dir}\n"
        preview_text += f"Selected Files: {len(selected_paths)} of {len(self.scanned_candidates)}\n"
        preview_text += f"Recursive: {self.var_recursive.get()}\n"
        preview_text += f"Destination: {self.output_dir}\n"
        preview_text += f"{'=' * 60}\n\n"
        preview_text += f"PROJECTED HIERARCHICAL TREE MAP:\n"
        preview_text += f"{'-' * 60}\n"
        preview_text += tree
        self.lbl_preview_title.configure(text="Projected Tree Map")
        self.lbl_preview_meta.configure(text=f"{len(selected_paths)} files selected")
        self._show_preview_text(preview_text)

    def _show_preview_text(self, text: str):
        self.txt_preview.configure(state="normal")
        self.txt_preview.delete("1.0", "end")
        self.txt_preview.insert("1.0", text)
        self.txt_preview.configure(state="disabled")

    def select_all(self):
        for var in self.checkbox_vars.values():
            var.set(True)
        self._on_item_toggled()

    def deselect_all(self):
        for var in self.checkbox_vars.values():
            var.set(False)
        self._on_item_toggled()

    def invert_selection(self):
        for var in self.checkbox_vars.values():
            var.set(not var.get())
        self._on_item_toggled()

    def _execute_aggregation(self):
        # If already aggregated once, do a fresh scan from disk first while preserving any exclusions
        if self.has_aggregated:
            excluded_paths = {path for path, var in self.checkbox_vars.items() if not var.get()}
            sel_type = self.type_var.get()
            custom_ext = self.entry_custom.get().strip() if sel_type == "Custom" else None
            is_recursive = self.var_recursive.get()

            self.scanned_candidates = collect_files_for_aggregation(
                target_dir=self.target_dir,
                file_type=sel_type,
                custom_ext=custom_ext,
                recursive=is_recursive
            )

            # Rebuild candidate checklist with latest disk contents and preserved exclusions
            for w in self.file_scroll_frame.winfo_children():
                w.destroy()
            self.checkbox_vars.clear()

            for item in self.scanned_candidates:
                full_path = item["full_path"]
                is_checked = (full_path not in excluded_paths)
                var = ctk.BooleanVar(value=is_checked)
                self.checkbox_vars[full_path] = var

                item_frame = ctk.CTkFrame(self.file_scroll_frame, fg_color="transparent")
                item_frame.pack(fill="x", pady=2, padx=4)

                chk = ctk.CTkCheckBox(
                    item_frame,
                    text=item["rel_path"],
                    variable=var,
                    command=self._on_item_toggled,
                    font=ctk.CTkFont(size=11)
                )
                chk.pack(side="left", fill="x", expand=True)

                btn_inspect = ctk.CTkButton(
                    item_frame,
                    text=f"{item['size'] / 1024:.1f} KB" if item['size'] >= 1024 else f"{item['size']} B",
                    width=65,
                    height=20,
                    font=ctk.CTkFont(size=10),
                    fg_color="gray25",
                    hover_color="gray35",
                    command=lambda p=full_path, it=item: self._inspect_file(p, it)
                )
                btn_inspect.pack(side="right", padx=(4, 0))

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

            # Preview the complete generated aggregate report (ALL lines loaded!)
            preview_content = read_file_preview(created_path, max_lines=None)
            self.lbl_preview_title.configure(text=f"Report: {result['output_filename']}")
            self.lbl_preview_meta.configure(text=f"{result['total_lines']} lines | {result['file_size']/1024:.1f} KB")
            self._show_preview_text(preview_content)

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
