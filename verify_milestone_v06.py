import os
import sys
import datetime

sys.path.insert(0, r"E:\DOCU")

from src.utils.file_scanner import read_file_preview, read_entire_file
from src.ui.app import FileBrowserApp
from src.ui.aggregate_modal import AggregateModal

def run_diagnostics():
    log_lines = []
    log_lines.append("=== DOCU Milestone v0.06 Verification Log ===")
    log_lines.append(f"Timestamp: {datetime.datetime.now().isoformat()}")
    log_lines.append(f"Target Directory: E:\\DOCU")
    log_lines.append(f"Python: {sys.version}")

    # 1. Test read_file_preview with max_lines=None on actual large report
    test_report_path = r"E:\DOCU\Reports\aggregate_stages_ALL_20260930_162639.txt"
    assert os.path.exists(test_report_path), f"Sample report {test_report_path} not found!"
    
    with open(test_report_path, "r", encoding="utf-8") as f:
        actual_line_count = sum(1 for _ in f)
    
    log_lines.append(f"\n[Test 1] Large File Complete Read Test:")
    log_lines.append(f"Target file: {os.path.basename(test_report_path)}")
    log_lines.append(f"Actual line count in file: {actual_line_count}")

    # Test with max_lines=None
    full_content = read_file_preview(test_report_path, max_lines=None)
    loaded_lines = len(full_content.splitlines())
    log_lines.append(f"Lines loaded with max_lines=None: {loaded_lines}")
    assert loaded_lines == actual_line_count, f"Line count mismatch! Expected {actual_line_count}, got {loaded_lines}"
    assert loaded_lines > 7000, f"Expected >7000 lines, got {loaded_lines}"
    log_lines.append("-> Full File Reading (No Truncation) Test: PASSED")

    # 2. Test AggregateModal Preview with large report
    log_lines.append("\n[Test 2] AggregateModal Preview Textbox Complete Loading Test:")
    app = FileBrowserApp(initial_dir=r"E:\DOCU")
    app.update()

    modal = AggregateModal(app, target_dir=r"E:\DOCU")
    modal.update()

    # Verify Copy button exists
    assert hasattr(modal, "btn_copy_preview"), "btn_copy_preview is missing!"
    log_lines.append(" - btn_copy_preview exists in AggregateModal: TRUE")

    # Test loading the large report into modal preview
    modal._show_preview_text(full_content)
    displayed_text = modal.txt_preview.get("1.0", "end-1c")
    displayed_lines = len(displayed_text.splitlines())
    log_lines.append(f" - Lines present in modal txt_preview: {displayed_lines}")
    assert displayed_lines == actual_line_count, f"Displayed lines mismatch! Expected {actual_line_count}, got {displayed_lines}"

    # Verify clipboard copy method
    modal._copy_preview_content()
    log_lines.append(" - Executed _copy_preview_content() successfully.")

    modal.destroy()
    app.destroy()
    log_lines.append(" - Modal and App destroyed cleanly.")
    log_lines.append("-> Modal Preview Complete Content Test: PASSED")

    log_lines.append("\n=== All Verification Tests Passed Successfully for v0.06 ===")

    res_dir = r"E:\DOCU\results\v0.06"
    os.makedirs(res_dir, exist_ok=True)
    log_file = os.path.join(res_dir, "operational_log.txt")
    with open(log_file, "w", encoding="utf-8") as lf:
        lf.write("\n".join(log_lines))
    print(f"Log written to {log_file}")

if __name__ == "__main__":
    run_diagnostics()
