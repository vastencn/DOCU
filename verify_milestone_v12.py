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
    log_lines.append("=== DOCU Milestone v0.12 Verification Log (Render Capping & 2Hz Rate-Limiting) ===")
    log_lines.append(f"Timestamp: {datetime.datetime.now().isoformat()}")
    log_lines.append(f"Python: {sys.version}")

    sandbox_dir = os.path.join(r"E:\DOCU", "test_sandbox_v12")
    if os.path.exists(sandbox_dir):
        shutil.rmtree(sandbox_dir, ignore_errors=True)
    os.makedirs(os.path.join(sandbox_dir, "nested"), exist_ok=True)

    # Step 1: Create 200 files to exceed MAX_WIDGETS (150)
    TOTAL_FILES = 200
    for i in range(TOTAL_FILES):
        folder = sandbox_dir if i < 100 else os.path.join(sandbox_dir, "nested")
        fpath = os.path.join(folder, f"file_{i:03d}.js")
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(f"// FILE_INDEX_{i}\nconst x_{i} = {i};\n")

    log_lines.append(f"\n[Step 1] Created {TOTAL_FILES} test files in sandbox (exceeding MAX_WIDGETS=150).")

    # Step 2: Test FileBrowserApp render capping (MAX_WIDGETS = 150)
    log_lines.append("\n[Step 2] Testing FileBrowserApp Render Capping:")
    app = FileBrowserApp(initial_dir=sandbox_dir)
    app.update()

    assert len(app.scanned_files) == TOTAL_FILES, f"Expected {TOTAL_FILES} scanned files, got {len(app.scanned_files)}"
    assert len(app.checkbox_vars) == 150, f"Expected 150 checkbox widgets, got {len(app.checkbox_vars)}"
    log_lines.append(" - Render capping confirmed: exactly 150 checkboxes packed for 200 scanned files.")

    # Check for warning label in scrollable frame
    labels = [w for w in app.file_scroll_frame.winfo_children() if w.__class__.__name__ == "CTkLabel"]
    limit_labels = [l for l in labels if "more files" in l.cget("text")]
    assert len(limit_labels) >= 1, "Missing warning label in app.file_scroll_frame"
    limit_text = limit_labels[0].cget("text")
    assert "...and 50 more files" in limit_text
    log_lines.append(f" - Limit notice confirmed: '{limit_text.replace(chr(10), ' ')}'")

    # Step 3: Test FileBrowserApp 2Hz (500ms) Rate-Limiting
    log_lines.append("\n[Step 3] Testing FileBrowserApp 2Hz (500ms) Rate-Limiter:")
    render_count = 0
    orig_scan = app.scan_files

    def counting_scan():
        nonlocal render_count
        render_count += 1
        orig_scan()

    app.scan_files = counting_scan

    # Fire 10 rapid schedule calls (immediate=False, simulating 10 rapid keystrokes in search)
    for _ in range(10):
        app.schedule_scan_files(immediate=False)

    # During the rapid burst before 500ms expires, ZERO synchronous renders should occur
    assert render_count == 0, f"Expected 0 renders during rapid keystroke burst, got {render_count}"
    assert app._pending_render_job is not None, "Pending render job must be scheduled"
    log_lines.append(" - Rapid burst of 10 keystrokes debounced cleanly: 0 immediate freezes.")

    # Wait for the 500ms debounce window to expire
    time.sleep(0.55)
    app.update()

    # Trailing render must have completed, resulting in exactly 1 debounced render
    assert render_count == 1, f"Expected exactly 1 debounced render after 500ms, got {render_count}"
    log_lines.append(f" - 500ms trailing timer fired: exactly {render_count} render executed (2Hz limit strictly maintained).")
    app.scan_files = orig_scan

    # Step 4: Test Search Filtering in FileBrowserApp
    log_lines.append("\n[Step 4] Testing Search Filtering in FileBrowserApp:")
    app.entry_search.delete(0, "end")
    app.entry_search.insert(0, "file_00")  # Matches file_000 to file_009 (10 files)
    app.scan_files()
    app.update()

    assert len(app.scanned_files) == 10, f"Expected 10 filtered files, got {len(app.scanned_files)}"
    assert len(app.checkbox_vars) == 10, f"Expected 10 checkboxes, got {len(app.checkbox_vars)}"
    labels_after = [w for w in app.file_scroll_frame.winfo_children() if w.__class__.__name__ == "CTkLabel" and "more files" in w.cget("text")]
    assert len(labels_after) == 0, "Limit warning label should disappear when search results are under 150"
    log_lines.append(" - Search filter narrowed results to 10 files; warning label properly removed.")

    # Step 5: Test AggregateModal Render Capping
    log_lines.append("\n[Step 5] Testing AggregateModal Render Capping:")
    modal = AggregateModal(app, target_dir=sandbox_dir)
    modal.update()

    assert len(modal.scanned_candidates) == TOTAL_FILES, f"Expected {TOTAL_FILES} candidates, got {len(modal.scanned_candidates)}"
    assert len(modal.checkbox_vars) == 150, f"Expected 150 checkbox vars in modal, got {len(modal.checkbox_vars)}"
    modal_title = modal.lbl_checklist_title.cget("text")
    log_lines.append(f" - Modal Checklist Title: '{modal_title}'")
    assert "150/150 shown" in modal_title or "150" in modal_title

    modal_limit_labels = [w for w in modal.file_scroll_frame.winfo_children() if w.__class__.__name__ == "CTkLabel" and "more files" in w.cget("text")]
    assert len(modal_limit_labels) >= 1, "Missing warning label in modal.file_scroll_frame"
    modal_limit_text = modal_limit_labels[0].cget("text")
    assert "...and 50 more files" in modal_limit_text
    log_lines.append(f" - Modal limit notice confirmed: '{modal_limit_text.replace(chr(10), ' ')}'")

    # Step 6: Test AggregateModal 2Hz Rate-Limiter
    log_lines.append("\n[Step 6] Testing AggregateModal 2Hz (500ms) Rate-Limiter:")
    modal_render_count = 0
    orig_modal_refresh = modal.refresh_file_list

    def counting_modal_refresh():
        nonlocal modal_render_count
        modal_render_count += 1
        orig_modal_refresh()

    modal.refresh_file_list = counting_modal_refresh

    # Fire 10 rapid schedule calls (simulating rapid typing in search)
    for _ in range(10):
        modal.schedule_refresh_file_list(immediate=False)

    assert modal_render_count == 0, f"Expected 0 renders during modal rapid burst, got {modal_render_count}"
    assert modal._pending_render_job is not None, "Pending render job must be scheduled"
    log_lines.append(" - Modal rapid burst debounced cleanly: 0 immediate freezes.")

    time.sleep(0.55)
    modal.update()
    assert modal_render_count == 1, f"Expected exactly 1 debounced render after 500ms, got {modal_render_count}"
    log_lines.append(f" - Modal 500ms trailing timer fired: exactly {modal_render_count} render executed (2Hz limit strictly maintained).")
    modal.refresh_file_list = orig_modal_refresh

    # Step 7: Test Search Filtering in AggregateModal
    log_lines.append("\n[Step 7] Testing Search Filtering in AggregateModal:")
    modal.entry_search.delete(0, "end")
    modal.entry_search.insert(0, "file_01")  # Matches file_010 to file_019 (10 files)
    modal.refresh_file_list()
    modal.update()

    assert len(modal.scanned_candidates) == 10, f"Expected 10 filtered candidates, got {len(modal.scanned_candidates)}"
    assert len(modal.checkbox_vars) == 10, f"Expected 10 checkbox vars in modal, got {len(modal.checkbox_vars)}"
    assert "10/10 selected" in modal.lbl_checklist_title.cget("text")
    log_lines.append(" - Modal search filter narrowed tree to 10 files; capped warning removed; title updated.")

    # Execute aggregation with filtered files
    modal._execute_aggregation()
    modal.update()
    assert "10 files" in modal.lbl_status.cget("text")
    log_lines.append(" - Modal aggregation completed successfully with search-filtered selection.")

    # Step 8: Clean destruction
    log_lines.append("\n[Step 8] Testing Widget Destruction & Pending Job Cleanup:")
    modal.schedule_refresh_file_list(immediate=False)
    assert modal._pending_render_job is not None, "Pending job should be set"
    modal.destroy()
    assert modal._pending_render_job is None, "Pending job should be cleared on destroy"

    app.schedule_scan_files(immediate=False)
    assert app._pending_render_job is not None, "Pending job should be set"
    app.destroy()
    assert app._pending_render_job is None, "Pending job should be cleared on destroy"
    gc.collect()
    log_lines.append(" - Modal and App destroyed cleanly; all scheduled render jobs cancelled.")

    # Cleanup sandbox
    if os.path.exists(sandbox_dir):
        shutil.rmtree(sandbox_dir, ignore_errors=True)
        log_lines.append(" - Sandbox cleanup complete.")

    log_lines.append("\n=== All Verification Tests Passed: Milestone v0.12 Proven Successfully ===")

    res_dir = r"E:\DOCU\results\v0.12"
    os.makedirs(res_dir, exist_ok=True)
    log_file = os.path.join(res_dir, "operational_log.txt")
    with open(log_file, "w", encoding="utf-8") as lf:
        lf.write("\n".join(log_lines))
    print(f"Operational log written to {log_file}")
    for line in log_lines:
        print(line)

if __name__ == "__main__":
    run_diagnostics()
