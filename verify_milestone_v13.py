import os
import sys
import time
import shutil
import datetime
import gc

sys.path.insert(0, r"E:\DOCU")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from src.utils.aggregator import collect_files_for_aggregation
from src.ui.app import FileBrowserApp
from src.ui.aggregate_modal import AggregateModal

def run_diagnostics():
    log_lines = []
    log_lines.append("=== DOCU Milestone v0.13 Verification Log (Render Capping Expanded to 500) ===")
    log_lines.append(f"Timestamp: {datetime.datetime.now().isoformat()}")
    log_lines.append(f"Python: {sys.version}")

    sandbox_dir = os.path.join(r"E:\DOCU", "test_sandbox_v13")
    if os.path.exists(sandbox_dir):
        shutil.rmtree(sandbox_dir, ignore_errors=True)
    os.makedirs(os.path.join(sandbox_dir, "nested"), exist_ok=True)

    # Step 1: Create 300 test files (exceeds old 150 limit, within new 500 limit)
    for i in range(300):
        folder = sandbox_dir if i < 150 else os.path.join(sandbox_dir, "nested")
        fpath = os.path.join(folder, f"file_{i:03d}.js")
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(f"// FILE_{i}\nconst x_{i} = {i};\n")

    log_lines.append("\n[Step 1] Created 300 files in sandbox (verifying full rendering above old 150 threshold).")

    # Step 2: Verify FileBrowserApp renders all 300 files without capping
    log_lines.append("\n[Step 2] Testing FileBrowserApp with 300 files:")
    app = FileBrowserApp(initial_dir=sandbox_dir)
    app.update()

    assert len(app.scanned_files) == 300, f"Expected 300 scanned files, got {len(app.scanned_files)}"
    assert len(app.checkbox_vars) == 300, f"Expected 300 checkbox widgets rendered, got {len(app.checkbox_vars)}"
    app_limit_labels = [w for w in app.file_scroll_frame.winfo_children() if w.__class__.__name__ == "CTkLabel" and "more files" in w.cget("text")]
    assert len(app_limit_labels) == 0, "No overflow warning label should exist when file count (300) <= MAX_WIDGETS (500)"
    log_lines.append(" - FileBrowserApp verified: all 300 files rendered as active checkboxes (zero overflow warning).")

    # Step 3: Verify AggregateModal renders all 300 files without capping
    log_lines.append("\n[Step 3] Testing AggregateModal with 300 files:")
    modal = AggregateModal(app, target_dir=sandbox_dir)
    modal.update()

    assert len(modal.scanned_candidates) == 300, f"Expected 300 modal candidates, got {len(modal.scanned_candidates)}"
    assert len(modal.checkbox_vars) == 300, f"Expected 300 checkbox vars in modal, got {len(modal.checkbox_vars)}"
    modal_title = modal.lbl_checklist_title.cget("text")
    assert "300/300 selected" in modal_title, f"Expected '300/300 selected', got '{modal_title}'"
    modal_limit_labels = [w for w in modal.file_scroll_frame.winfo_children() if w.__class__.__name__ == "CTkLabel" and "more files" in w.cget("text")]
    assert len(modal_limit_labels) == 0, "No overflow warning should exist in modal for 300 files"
    log_lines.append(" - AggregateModal verified: all 300 files rendered in tree, title shows '300/300 selected'.")

    modal.destroy()
    modal = None

    # Step 4: Add 250 more files to reach 550 files total (exceeding new MAX_WIDGETS=500 by 50)
    log_lines.append("\n[Step 4] Expanding sandbox to 550 files (exceeding MAX_WIDGETS=500):")
    for i in range(300, 550):
        folder = os.path.join(sandbox_dir, "nested")
        fpath = os.path.join(folder, f"file_{i:03d}.js")
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(f"// FILE_{i}\nconst x_{i} = {i};\n")
    log_lines.append(" - Added 250 files; total 550 files in sandbox.")

    # Step 5: Test FileBrowserApp capping at exactly 500 with overflow banner
    log_lines.append("\n[Step 5] Testing FileBrowserApp Render Capping at 500:")
    app.scan_files()
    app.update()

    assert len(app.scanned_files) == 550, f"Expected 550 scanned files, got {len(app.scanned_files)}"
    assert len(app.checkbox_vars) == 500, f"Expected exactly 500 checkbox widgets, got {len(app.checkbox_vars)}"
    app_limit_labels_550 = [w for w in app.file_scroll_frame.winfo_children() if w.__class__.__name__ == "CTkLabel" and "more files" in w.cget("text")]
    assert len(app_limit_labels_550) >= 1, "Overflow warning label must be present when count exceeds 500"
    limit_text = app_limit_labels_550[0].cget("text")
    assert "...and 50 more files" in limit_text
    log_lines.append(f" - FileBrowserApp 500 cap verified: 500 checkboxes rendered with notice '{limit_text.replace(chr(10), ' ')}'.")

    # Step 6: Test AggregateModal capping at exactly 500 with overflow banner
    log_lines.append("\n[Step 6] Testing AggregateModal Render Capping at 500:")
    modal = AggregateModal(app, target_dir=sandbox_dir)
    modal.update()

    assert len(modal.scanned_candidates) == 550, f"Expected 550 modal candidates, got {len(modal.scanned_candidates)}"
    assert len(modal.checkbox_vars) == 500, f"Expected exactly 500 checkbox vars, got {len(modal.checkbox_vars)}"
    modal_title_550 = modal.lbl_checklist_title.cget("text")
    assert "500/500 shown" in modal_title_550, f"Expected '500/500 shown', got '{modal_title_550}'"
    modal_limit_labels_550 = [w for w in modal.file_scroll_frame.winfo_children() if w.__class__.__name__ == "CTkLabel" and "more files" in w.cget("text")]
    assert len(modal_limit_labels_550) >= 1, "Overflow warning label must be present in modal"
    modal_notice = modal_limit_labels_550[0].cget("text")
    assert "...and 50 more files" in modal_notice
    log_lines.append(f" - AggregateModal 500 cap verified: 500 files shown in tree with notice '{modal_notice.replace(chr(10), ' ')}'.")

    # Step 7: Test search filter narrows down results under 500 threshold
    log_lines.append("\n[Step 7] Testing Search Filtering to Narrow Results:")
    modal.entry_search.delete(0, "end")
    modal.entry_search.insert(0, "file_00")  # Matches 10 files
    modal.refresh_file_list()
    modal.update()

    assert len(modal.scanned_candidates) == 10, f"Expected 10 filtered files, got {len(modal.scanned_candidates)}"
    assert len(modal.checkbox_vars) == 10, f"Expected 10 checkboxes, got {len(modal.checkbox_vars)}"
    assert "10/10 selected" in modal.lbl_checklist_title.cget("text")
    modal_limit_after = [w for w in modal.file_scroll_frame.winfo_children() if w.__class__.__name__ == "CTkLabel" and "more files" in w.cget("text")]
    assert len(modal_limit_after) == 0, "Warning label should disappear when search narrows under 500"
    log_lines.append(" - Search filter verified: narrowed to 10 files; warning label removed; title updated.")

    # Step 8: Clean destruction and cleanup
    log_lines.append("\n[Step 8] Testing Widget Destruction & Cleanup:")
    modal.destroy()
    app.destroy()
    gc.collect()
    log_lines.append(" - Modal and App destroyed cleanly.")

    if os.path.exists(sandbox_dir):
        shutil.rmtree(sandbox_dir, ignore_errors=True)
        log_lines.append(" - Sandbox cleanup complete.")

    log_lines.append("\n=== All Verification Tests Passed: Milestone v0.13 Proven Successfully ===")

    res_dir = r"E:\DOCU\results\v0.13"
    os.makedirs(res_dir, exist_ok=True)
    log_file = os.path.join(res_dir, "operational_log.txt")
    with open(log_file, "w", encoding="utf-8") as lf:
        lf.write("\n".join(log_lines))
    print(f"Operational log written to {log_file}")
    for line in log_lines:
        print(line)

if __name__ == "__main__":
    run_diagnostics()
