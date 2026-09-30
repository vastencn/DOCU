import os
import sys
import subprocess
import datetime

sys.path.insert(0, r"E:\DOCU")

def run_diagnostics():
    log_lines = []
    log_lines.append("=== DOCU Milestone v0.05 Verification Log ===")
    log_lines.append(f"Timestamp: {datetime.datetime.now().isoformat()}")
    log_lines.append(f"Target Directory: E:\\DOCU")
    log_lines.append(f"Python: {sys.version}")

    # 1. Check run.bat existence and contents
    log_lines.append("\n[Test 1] Launcher Batch Script Inspection:")
    bat_path = os.path.join(r"E:\DOCU", "run.bat")
    assert os.path.exists(bat_path), "run.bat does not exist!"
    log_lines.append(f" - run.bat location: {bat_path} (FOUND)")

    with open(bat_path, "r", encoding="utf-8") as f:
        bat_content = f.read()

    log_lines.append(" - Checking run.bat content directives:")
    assert "python main.py" in bat_content, "Missing 'python main.py' invocation in batch file!"
    log_lines.append("   * python main.py command: FOUND")

    assert "%~dp0" in bat_content, "Missing '%~dp0' directory resolution!"
    log_lines.append("   * Directory normalization (%~dp0): FOUND")

    assert "where python" in bat_content, "Missing Python availability pre-flight check!"
    log_lines.append("   * Python environment check: FOUND")

    log_lines.append("-> Launcher Batch Script Test: PASSED")

    # 2. Verify allowed extension in docu_backup.py
    log_lines.append("\n[Test 2] Backup Script Extensions Configuration:")
    with open(r"E:\DOCU\docu_backup.py", "r", encoding="utf-8") as f:
        backup_content = f.read()
    assert '".bat"' in backup_content or "'.bat'" in backup_content, ".bat not present in ALLOWED_EXTS!"
    log_lines.append(" - .bat extension included in docu_backup.py ALLOWED_EXTS: PASSED")

    log_lines.append("\n=== All Verification Tests Passed Successfully for v0.05 ===")

    # Write log to results/v0.05/operational_log.txt
    res_dir = r"E:\DOCU\results\v0.05"
    os.makedirs(res_dir, exist_ok=True)
    log_file = os.path.join(res_dir, "operational_log.txt")
    with open(log_file, "w", encoding="utf-8") as lf:
        lf.write("\n".join(log_lines))
    print(f"Log written to {log_file}")

if __name__ == "__main__":
    run_diagnostics()
