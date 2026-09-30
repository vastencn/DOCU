import os
import sys
import datetime

sys.path.insert(0, r"E:\DOCU")

from src.utils.aggregator import (
    collect_files_for_aggregation,
    create_aggregate_file,
    generate_tree_map
)
from src.ui.app import FileBrowserApp
from src.ui.aggregate_modal import AggregateModal

def run_diagnostics():
    log_lines = []
    log_lines.append("=== DOCU Milestone v0.04 Verification Log ===")
    log_lines.append(f"Timestamp: {datetime.datetime.now().isoformat()}")
    log_lines.append(f"Target Directory: E:\\DOCU")
    log_lines.append(f"Python: {sys.version}")

    # 1. Test Recursive vs Non-Recursive Scanning
    log_lines.append("\n[Test 1] Recursive vs Non-Recursive Scan Comparison:")
    rec_files = collect_files_for_aggregation(r"E:\DOCU", file_type="All", recursive=True)
    non_rec_files = collect_files_for_aggregation(r"E:\DOCU", file_type="All", recursive=False)
    
    log_lines.append(f" - Recursive=True found {len(rec_files)} files.")
    log_lines.append(f" - Recursive=False found {len(non_rec_files)} files.")
    assert len(rec_files) > len(non_rec_files), "Recursive scan should find more files than non-recursive!"
    assert any("src" in f["rel_path"] for f in rec_files), "Subdirectory 'src' files should be in recursive scan!"
    assert not any("src" in f["rel_path"] for f in non_rec_files), "Subdirectory files should NOT be in non-recursive scan!"
    log_lines.append("-> Recursive Parameter Test: PASSED")

    # 2. Test AggregateModal UI Lifecycle & Default Auto-Checked State
    log_lines.append("\n[Test 2] AggregateModal Lifecycle & Auto-Selection:")
    app = FileBrowserApp(initial_dir=r"E:\DOCU")
    app.update()

    modal = AggregateModal(app, target_dir=r"E:\DOCU")
    modal.update()

    # Check Recursive is checked by default
    assert modal.var_recursive.get() is True, "Include Recursive MUST be checked by default!"
    log_lines.append(" - Include Recursive default value: TRUE (PASSED)")

    # Check all candidate files are checked by default
    total_candidates = len(modal.scanned_candidates)
    checked_count = sum(1 for v in modal.checkbox_vars.values() if v.get())
    log_lines.append(f" - Total candidates: {total_candidates}, Initially checked: {checked_count}")
    assert total_candidates > 0, "No candidate files found!"
    assert total_candidates == checked_count, "All files MUST be auto-checked by default!"
    log_lines.append("-> Auto-Check All Candidates Test: PASSED")

    # 3. Test Selective Exclusion ("Not this one, not this one")
    log_lines.append("\n[Test 3] Selective File Exclusion Test:")
    # Pick one file to exclude, e.g. package.json or main.py
    file_to_exclude = modal.scanned_candidates[0]
    excluded_path = file_to_exclude["full_path"]
    excluded_rel = file_to_exclude["rel_path"]
    log_lines.append(f" - Deselecting / excluding: {excluded_rel}")
    
    # Uncheck it
    modal.checkbox_vars[excluded_path].set(False)
    modal._on_item_toggled()

    new_checked_count = sum(1 for v in modal.checkbox_vars.values() if v.get())
    log_lines.append(f" - Updated checked count: {new_checked_count}/{total_candidates}")
    assert new_checked_count == total_candidates - 1, "Deselection count mismatch!"

    # 4. Execute Aggregation with Exclusion
    log_lines.append("\n[Test 4] Execution of Aggregation with Excluded File:")
    selected_items = [
        it for it in modal.scanned_candidates
        if modal.checkbox_vars[it["full_path"]].get()
    ]
    res = create_aggregate_file(
        target_dir=modal.target_dir,
        file_type="All",
        output_dir=r"E:\DOCU\Reports",
        selected_files=selected_items,
        recursive=modal.var_recursive.get()
    )
    
    out_path = res["output_path"]
    log_lines.append(f" - Created aggregate file: {out_path}")
    log_lines.append(f" - Total files in report: {res['total_files']}, Total lines: {res['total_lines']}")
    assert os.path.exists(out_path), "Report file not created!"
    assert res['total_files'] == new_checked_count, "Report file count does not match selected count!"

    # Verify content excludes the unchecked file
    with open(out_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert f"// FILE: {file_to_exclude['name']}" not in content, f"Excluded file {file_to_exclude['name']} found in report!"
    log_lines.append(f" - Confirmed {file_to_exclude['name']} was successfully excluded from report.")

    # Verify line numbering format <num>::<content>
    assert "1::" in content, "Line numbering format missing!"
    log_lines.append(" - Line number format <num>::<content> verified.")

    modal.destroy()
    app.destroy()
    log_lines.append(" - Modal and App cleanly destroyed.")

    log_lines.append("\n=== All Verification Tests Passed Successfully for v0.04 ===")

    # Write log to results/v0.04/operational_log.txt
    res_dir = r"E:\DOCU\results\v0.04"
    os.makedirs(res_dir, exist_ok=True)
    log_file = os.path.join(res_dir, "operational_log.txt")
    with open(log_file, "w", encoding="utf-8") as lf:
        lf.write("\n".join(log_lines))
    print(f"Log written to {log_file}")

if __name__ == "__main__":
    run_diagnostics()
