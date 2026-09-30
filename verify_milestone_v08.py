import os
import sys
import time
import datetime
import shutil

sys.path.insert(0, r"E:\DOCU")

from src.ui.app import FileBrowserApp
from src.ui.aggregate_modal import AggregateModal

def run_diagnostics():
    log_lines = []
    log_lines.append("=== DOCU Milestone v0.08 Verification Log (Cache-Free Live Verification) ===")
    log_lines.append(f"Timestamp: {datetime.datetime.now().isoformat()}")
    log_lines.append(f"Target Directory: E:\\DOCU\\test_sandbox_v08")
    log_lines.append(f"Python: {sys.version}")

    sandbox_dir = os.path.join(r"E:\DOCU", "test_sandbox_v08")
    if os.path.exists(sandbox_dir):
        shutil.rmtree(sandbox_dir, ignore_errors=True)
    os.makedirs(sandbox_dir, exist_ok=True)

    app = FileBrowserApp(initial_dir=sandbox_dir)
    app.update()

    modal = AggregateModal(app, target_dir=sandbox_dir)
    modal.update()

    test_file_path = os.path.join(sandbox_dir, "test_live_cycle.js")
    new_file_path = os.path.join(sandbox_dir, "new_live_file.txt")
    
    try:
        # Step 1: Write initial version to disk
        log_lines.append("\n[Cycle 1] Initial File Write to Disk:")
        with open(test_file_path, "w", encoding="utf-8") as f:
            f.write("// INITIAL VERSION\nconst state = 'DATA_V1_INITIAL_STATE';\n")
        log_lines.append(" - Written 'DATA_V1_INITIAL_STATE' to test_live_cycle.js")

        # Run aggregation
        modal._execute_aggregation()
        modal.update()

        preview_1 = modal.txt_preview.get("1.0", "end-1c")
        assert "DATA_V1_INITIAL_STATE" in preview_1, "Cycle 1 failed: Initial data not found in preview!"
        assert "DATA_V2_MODIFIED_STATE" not in preview_1
        log_lines.append(" - Cycle 1 Verified: Aggregate preview contains 'DATA_V1_INITIAL_STATE'")

        # Step 2: Modify file directly on disk
        time.sleep(1) # Ensure distinct timestamp
        log_lines.append("\n[Cycle 2] Modify File on Disk and Trigger Regenerate:")
        with open(test_file_path, "w", encoding="utf-8") as f:
            f.write("// MODIFIED VERSION\nconst state = 'DATA_V2_MODIFIED_STATE';\n")
        log_lines.append(" - Overwritten test_live_cycle.js on disk with 'DATA_V2_MODIFIED_STATE'")

        # Trigger regeneration
        modal._execute_aggregation()
        modal.update()

        preview_2 = modal.txt_preview.get("1.0", "end-1c")
        assert "DATA_V2_MODIFIED_STATE" in preview_2, "Cycle 2 failed: Fresh disk modification was not read!"
        assert "DATA_V1_INITIAL_STATE" not in preview_2, "Cycle 2 failed: Stale version was found!"
        log_lines.append(" - Cycle 2 Verified: Aggregate preview refreshed with 'DATA_V2_MODIFIED_STATE' (No stale RAM data!)")

        # Step 3: Modify again with version 3
        time.sleep(1)
        log_lines.append("\n[Cycle 3] Second Disk Modification and Trigger Regenerate:")
        with open(test_file_path, "w", encoding="utf-8") as f:
            f.write("// THIRD VERSION\nconst state = 'DATA_V3_FINAL_STATE';\n")
        log_lines.append(" - Overwritten test_live_cycle.js on disk with 'DATA_V3_FINAL_STATE'")

        # Trigger regeneration again
        modal._execute_aggregation()
        modal.update()

        preview_3 = modal.txt_preview.get("1.0", "end-1c")
        assert "DATA_V3_FINAL_STATE" in preview_3, "Cycle 3 failed: Third disk modification was not read!"
        assert "DATA_V2_MODIFIED_STATE" not in preview_3, "Cycle 3 failed: Previous version remained!"
        log_lines.append(" - Cycle 3 Verified: Aggregate preview refreshed with 'DATA_V3_FINAL_STATE'")

        # Step 4: Add a new file on disk and regenerate
        time.sleep(1)
        log_lines.append("\n[Cycle 4] Add Brand-New File to Directory and Trigger Regenerate:")
        with open(new_file_path, "w", encoding="utf-8") as f:
            f.write("Line 1: Brand new file added dynamically.\nLine 2: Proving live directory scanning.\n")
        log_lines.append(" - Created new_live_file.txt in target directory.")

        modal._execute_aggregation()
        modal.update()

        preview_4 = modal.txt_preview.get("1.0", "end-1c")
        assert "DATA_V3_FINAL_STATE" in preview_4, "Cycle 4 failed: Existing file not found!"
        assert "Brand new file added dynamically." in preview_4, "Cycle 4 failed: New file was not discovered on regenerate!"
        log_lines.append(" - Cycle 4 Verified: Dynamically added file discovered and included in aggregate!")

    finally:
        modal.destroy()
        app.destroy()
        if os.path.exists(sandbox_dir):
            shutil.rmtree(sandbox_dir, ignore_errors=True)
            log_lines.append(" - Cleaned up test sandbox directory.")

    log_lines.append("\n=== All Verification Tests Passed: 100% Cache-Free Live Disk I/O Proven ===")

    res_dir = r"E:\DOCU\results\v0.08"
    os.makedirs(res_dir, exist_ok=True)
    log_file = os.path.join(res_dir, "operational_log.txt")
    with open(log_file, "w", encoding="utf-8") as lf:
        lf.write("\n".join(log_lines))
    print(f"Log written to {log_file}")
    for line in log_lines:
        print(line)

if __name__ == "__main__":
    run_diagnostics()
