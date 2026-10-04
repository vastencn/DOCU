import os
import sys
import shutil
import datetime
import customtkinter as ctk

# Ensure root is on path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from src.ui.app import DocuApp
from src.utils.aggregator import collect_files_for_aggregation, create_aggregate_file

RESULTS_DIR = os.path.join(BASE_DIR, "results", "v0.17")
LOG_FILE = os.path.join(RESULTS_DIR, "operational_log.txt")
SANDBOX_DIR = os.path.join(BASE_DIR, "scratch_sandbox_v17")

EXPECTED_DEFAULT_DIR = r"E:\FLOW-ER\packages\mindscape\raw_mindscape\js"

def log(msg: str):
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode("ascii", errors="replace").decode("ascii"))
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write("=== DOCU Milestone v0.17 Verification Log (Default Opening Folder) ===\n")
        f.write(f"Timestamp: {datetime.datetime.now().isoformat()}\n")
        f.write(f"Python: {sys.version}\n\n")

    log("[Step 1] Verifying main.py default configuration...")
    import main as main_module
    import inspect
    main_src = inspect.getsource(main_module.main)
    assert EXPECTED_DEFAULT_DIR in main_src, f"main.py does not contain expected default folder: {EXPECTED_DEFAULT_DIR}"
    log(f" - Verified main.py sets default initial_dir to: {EXPECTED_DEFAULT_DIR}")

    log("\n[Step 2] Testing DocuApp default instantiation without arguments...")
    # Instantiate DocuApp with no target_dir or initial_dir
    app_default = DocuApp()
    app_default.withdraw() # keep invisible during test
    app_default.update()

    target_dir_actual = app_default.target_dir
    entry_val = app_default.entry_folder.get().strip()

    expected_norm = os.path.normpath(EXPECTED_DEFAULT_DIR)
    actual_norm = os.path.normpath(target_dir_actual)
    entry_norm = os.path.normpath(entry_val)

    log(f" - DocuApp.target_dir: {target_dir_actual}")
    log(f" - DocuApp.entry_folder value: {entry_val}")

    assert actual_norm.lower() == expected_norm.lower(), f"Expected {expected_norm}, got {actual_norm}"
    assert entry_norm.lower() == expected_norm.lower(), f"Expected entry {expected_norm}, got {entry_norm}"
    log(" - Confirmed: DocuApp defaults to mindscape raw_mindscape/js upon startup.")
    app_default.destroy()

    log("\n[Step 3] Testing DocuApp with explicit target_dir override...")
    if os.path.exists(SANDBOX_DIR):
        shutil.rmtree(SANDBOX_DIR)
    os.makedirs(SANDBOX_DIR, exist_ok=True)

    # Populate sandbox with test files
    sandbox_files = {
        "index.js": "// main entry\nconsole.log('init');\n",
        "utils.js": "// utils\nexport function helper() { return true; }\n",
        "config.json": '{"mode": "test"}\n',
    }
    for fname, content in sandbox_files.items():
        with open(os.path.join(SANDBOX_DIR, fname), "w", encoding="utf-8") as f:
            f.write(content)

    sub_dir = os.path.join(SANDBOX_DIR, "components")
    os.makedirs(sub_dir, exist_ok=True)
    with open(os.path.join(sub_dir, "button.js"), "w", encoding="utf-8") as f:
        f.write("// button component\nexport const Button = () => null;\n")

    app_override = DocuApp(target_dir=SANDBOX_DIR)
    app_override.withdraw()
    app_override.update()

    assert os.path.normpath(app_override.target_dir).lower() == os.path.normpath(SANDBOX_DIR).lower()
    assert os.path.normpath(app_override.entry_folder.get().strip()).lower() == os.path.normpath(SANDBOX_DIR).lower()
    log(f" - Override confirmed: explicit target_dir ({SANDBOX_DIR}) correctly overrides default.")

    log("\n[Step 4] Testing Treeview population and selective aggregation in sandbox...")
    # Verify candidate count in sandbox
    candidates = app_override.scanned_candidates
    log(f" - Scanned candidates in sandbox: {len(candidates)} files.")
    assert len(candidates) == 4, f"Expected 4 files in sandbox, found {len(candidates)}"

    # Verify Treeview items
    tree_items = app_override.tree.get_children()
    log(f" - Root Treeview nodes: {len(tree_items)}")
    assert len(tree_items) > 0, "Treeview should have items rendered."

    # Test report generation
    app_override._execute_aggregation()
    app_override.update()

    assert app_override.has_aggregated is True
    assert app_override.last_generated_report is not None
    assert os.path.exists(app_override.last_generated_report)
    log(f" - Aggregate report generated: {os.path.basename(app_override.last_generated_report)}")

    with open(app_override.last_generated_report, "r", encoding="utf-8") as rf:
        report_content = rf.read()
    assert "button.js" in report_content
    assert "export function helper()" in report_content
    log(" - Report content integrity verified.")

    app_override.destroy()

    log("\n[Step 5] Cleaning up sandbox environment...")
    if os.path.exists(SANDBOX_DIR):
        shutil.rmtree(SANDBOX_DIR)
    log(" - Sandbox cleanup complete.")

    log("\n=== All Verification Tests Passed: Milestone v0.17 Proven Successfully ===")

if __name__ == "__main__":
    main()
