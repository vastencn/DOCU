import os
import sys
import datetime

sys.path.insert(0, r"E:\DOCU")

from src.ui.app import FileBrowserApp
from src.ui.aggregate_modal import AggregateModal

def run_diagnostics():
    log_lines = []
    log_lines.append("=== DOCU Milestone v0.07 Verification Log ===")
    log_lines.append(f"Timestamp: {datetime.datetime.now().isoformat()}")
    log_lines.append(f"Target Directory: E:\\DOCU")
    log_lines.append(f"Python: {sys.version}")

    app = FileBrowserApp(initial_dir=r"E:\DOCU")
    app.update()

    modal = AggregateModal(app, target_dir=r"E:\DOCU")
    modal.update()

    # 1. Test Initial Button State
    initial_btn_text = modal.btn_create.cget("text")
    log_lines.append(f"\n[Test 1] Initial Button State:")
    log_lines.append(f" - Button Text: {initial_btn_text}")
    assert "Create Aggregate" in initial_btn_text, "Expected initial button text to contain 'Create Aggregate'!"
    assert not modal.has_aggregated, "has_aggregated should be False initially!"
    log_lines.append("-> Initial Button State Test: PASSED")

    # 2. Test First Aggregation Run
    log_lines.append(f"\n[Test 2] First Aggregation Run:")
    modal._execute_aggregation()
    modal.update()

    assert modal.has_aggregated is True, "has_aggregated should be True after aggregation!"
    post_btn_text = modal.btn_create.cget("text")
    log_lines.append(f" - Post-aggregation Button Text: {post_btn_text}")
    assert "Regenerate" in post_btn_text, "Button text should change to Regenerate!"
    assert "Success" not in post_btn_text, "Button should NOT say 'Success'!"
    log_lines.append("-> Regenerate Button Transformation Test: PASSED")

    # 3. Test Fresh Scan & Regeneration on File Modification
    log_lines.append(f"\n[Test 3] Regeneration with Fresh Scan:")
    # Create a temporary scratch file to simulate updated/added files on disk
    temp_file_path = os.path.join(r"E:\DOCU", "temp_regenerate_test.txt")
    with open(temp_file_path, "w", encoding="utf-8") as tf:
        tf.write("line 1 of fresh test\nline 2 of fresh test\n")
    
    try:
        # Trigger regeneration
        modal._execute_aggregation()
        modal.update()

        regen_btn_text = modal.btn_create.cget("text")
        log_lines.append(f" - Regenerated Button Text: {regen_btn_text}")
        assert "Regenerate" in regen_btn_text, "Button text should remain Regenerate after rescan!"

        # Check preview text contains the new file
        preview_text = modal.txt_preview.get("1.0", "end-1c")
        assert "temp_regenerate_test.txt" in preview_text, "Fresh scan did not pick up newly added file!"
        log_lines.append(" - Fresh scan successfully picked up modified/added files from disk without reopening modal!")
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)

    log_lines.append("-> Live Regeneration & Disk Rescan Test: PASSED")

    modal.destroy()
    app.destroy()
    log_lines.append(" - Modal and App cleanly destroyed.")

    log_lines.append("\n=== All Verification Tests Passed Successfully for v0.07 ===")

    res_dir = r"E:\DOCU\results\v0.07"
    os.makedirs(res_dir, exist_ok=True)
    log_file = os.path.join(res_dir, "operational_log.txt")
    with open(log_file, "w", encoding="utf-8") as lf:
        lf.write("\n".join(log_lines))
    print(f"Log written to {log_file}")

if __name__ == "__main__":
    run_diagnostics()
