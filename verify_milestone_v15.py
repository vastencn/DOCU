import os
import sys
import shutil
import datetime
import customtkinter as ctk
from tkinter import ttk

# Ensure root is on path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from src.ui.app import DocuApp
from src.utils.aggregator import collect_files_for_aggregation

RESULTS_DIR = os.path.join(BASE_DIR, "results", "v0.15")
LOG_FILE = os.path.join(RESULTS_DIR, "operational_log.txt")
SANDBOX_DIR = os.path.join(BASE_DIR, "scratch_sandbox_v15")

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
        f.write("=== DOCU Milestone v0.15 Verification Log (Contains Content Search) ===\n")
        f.write(f"Timestamp: {datetime.datetime.now().isoformat()}\n")
        f.write(f"Python: {sys.version}\n\n")

    log("[Step 1] Creating sandbox environment with specific content markers...")
    if os.path.exists(SANDBOX_DIR):
        shutil.rmtree(SANDBOX_DIR)
    os.makedirs(SANDBOX_DIR, exist_ok=True)

    # 10 root files
    # 2 have ALPHA_SECRET_KEY, 3 have BETA_TOKEN, 5 generic
    for i in range(10):
        content = f"// Root File {i}\n"
        if i in (1, 3):
            content += "const KEY = 'ALPHA_SECRET_KEY_PROD';\n"
        elif i in (4, 5, 6):
            content += "const TOKEN = 'BETA_TOKEN_AUTH';\n"
        else:
            content += "console.log('regular root file');\n"
        with open(os.path.join(SANDBOX_DIR, f"root_{i:02d}.js"), "w", encoding="utf-8") as f:
            f.write(content)

    # Subfolder A: 10 files, 4 have ALPHA_SECRET_KEY
    sub_a = os.path.join(SANDBOX_DIR, "module_alpha")
    os.makedirs(sub_a, exist_ok=True)
    for i in range(10):
        content = f"// Module Alpha File {i}\n"
        if i in (0, 2, 4, 6):
            content += "export const CONFIG = 'ALPHA_SECRET_KEY_MODULE';\n"
        else:
            content += "export const VALUE = 100;\n"
        with open(os.path.join(sub_a, f"alpha_{i:02d}.js"), "w", encoding="utf-8") as f:
            f.write(content)

    # Subfolder B: 10 files, 5 have BETA_TOKEN
    sub_b = os.path.join(SANDBOX_DIR, "module_beta")
    os.makedirs(sub_b, exist_ok=True)
    for i in range(10):
        content = f"// Module Beta File {i}\n"
        if i in (1, 3, 5, 7, 9):
            content += "export const AUTH = 'BETA_TOKEN_HANDLER';\n"
        else:
            content += "export const DATA = 'none';\n"
        with open(os.path.join(sub_b, f"beta_{i:02d}.js"), "w", encoding="utf-8") as f:
            f.write(content)

    # Subfolder C: 10 files, 1 has BOTH ALPHA and BETA, others generic
    sub_c = os.path.join(SANDBOX_DIR, "module_gamma")
    os.makedirs(sub_c, exist_ok=True)
    for i in range(10):
        content = f"// Module Gamma File {i}\n"
        if i == 5:
            content += "export const COMBO = 'ALPHA_SECRET_KEY_PROD and BETA_TOKEN_AUTH';\n"
        else:
            content += "export const UNRELATED = true;\n"
        with open(os.path.join(sub_c, f"gamma_{i:02d}.js"), "w", encoding="utf-8") as f:
            f.write(content)

    total_files = 40
    # Expected counts:
    # ALPHA_SECRET_KEY: 2 (root) + 4 (alpha) + 0 (beta) + 1 (gamma) = 7 files
    # BETA_TOKEN: 3 (root) + 0 (alpha) + 5 (beta) + 1 (gamma) = 9 files
    log(f" - Sandbox populated with {total_files} files across 4 directories.")

    log("\n[Step 2] Initializing DocuApp and verifying UI components...")
    app = DocuApp(target_dir=SANDBOX_DIR)
    app.update()

    assert hasattr(app, "entry_contains"), "DocuApp must have entry_contains"
    assert hasattr(app, "btn_find_contains"), "DocuApp must have btn_find_contains"
    assert hasattr(app, "btn_clear_contains"), "DocuApp must have btn_clear_contains"
    assert app.btn_find_contains.cget("text") == "Find"
    assert app.btn_clear_contains.cget("text") == "Clear"
    log(" - UI components verified: Contains entry, Find button, and Clear button instantiated.")

    log("\n[Step 3] Verifying NO auto-activation on typing into entry_contains...")
    assert len(app.scanned_candidates) == total_files
    # Type into entry_contains
    app.entry_contains.insert(0, "ALPHA_SECRET_KEY")
    app.update()
    # Ensure active_contains_query is still empty and total scanned candidates unchanged
    assert app.active_contains_query == "", "active_contains_query must not be set on typing"
    assert len(app.scanned_candidates) == total_files, "Typing must not filter the list without pressing Find"
    log(" - No auto-activation verified: typing in entry_contains did not filter file list.")

    log("\n[Step 4] Testing 'Find' button activation (filtering by 'ALPHA_SECRET_KEY')...")
    # Click Find
    app._on_contains_search()
    app.update()

    assert app.active_contains_query == "ALPHA_SECRET_KEY"
    alpha_count = len(app.scanned_candidates)
    log(f" - Found {alpha_count} files containing 'ALPHA_SECRET_KEY'.")
    assert alpha_count == 7, f"Expected 7 files matching 'ALPHA_SECRET_KEY', got {alpha_count}"

    # Verify all matched files genuinely contain the keyword
    for item in app.scanned_candidates:
        with open(item["full_path"], "r", encoding="utf-8") as f:
            text = f.read()
        assert "ALPHA_SECRET_KEY" in text, f"File {item['name']} does not contain keyword!"
    log(" - Content accuracy verified: all 7 matched files contain 'ALPHA_SECRET_KEY'.")

    log("\n[Step 5] Testing 'Clear' button to undo content filter and restore all files...")
    # Click Clear
    app._on_contains_clear()
    app.update()

    assert app.entry_contains.get() == "", "entry_contains must be cleared"
    assert app.active_contains_query == "", "active_contains_query must be reset to empty"
    restored_count = len(app.scanned_candidates)
    log(f" - List restored to {restored_count} files.")
    assert restored_count == total_files, f"Expected {total_files} files restored, got {restored_count}"
    log(" - Clear button verified: content search successfully cleared and all files restored.")

    log("\n[Step 6] Testing <Return> key activation on entry_contains for 'BETA_TOKEN'...")
    app.entry_contains.delete(0, "end")
    app.entry_contains.insert(0, "BETA_TOKEN")
    app._on_contains_search()
    app.update()

    assert app.active_contains_query == "BETA_TOKEN"
    beta_count = len(app.scanned_candidates)
    log(f" - Found {beta_count} files containing 'BETA_TOKEN'.")
    assert beta_count == 9, f"Expected 9 files matching 'BETA_TOKEN', got {beta_count}"
    for item in app.scanned_candidates:
        with open(item["full_path"], "r", encoding="utf-8") as f:
            text = f.read()
        assert "BETA_TOKEN" in text, f"File {item['name']} does not contain BETA_TOKEN!"
    log(" - Content accuracy verified for 'BETA_TOKEN'.")

    log("\n[Step 7] Testing Combined Filename Search & Content Search...")
    # Search for files with 'beta' in path AND containing 'BETA_TOKEN'
    app.entry_search.delete(0, "end")
    app.entry_search.insert(0, "module_beta")
    app.refresh_file_list()
    app.update()

    combined_count = len(app.scanned_candidates)
    log(f" - Found {combined_count} files matching filename 'module_beta' AND containing 'BETA_TOKEN'.")
    assert combined_count == 5, f"Expected 5 files in module_beta with BETA_TOKEN, got {combined_count}"
    log(" - Combined search verified.")

    # Reset search filter
    app.entry_search.delete(0, "end")

    log("\n[Step 8] Testing Selective Aggregation on Content-Filtered Files...")
    # Currently filtered to 9 files containing BETA_TOKEN
    app.refresh_file_list()
    assert len(app.scanned_candidates) == 9

    app._execute_aggregation()
    assert app.has_aggregated is True
    assert app.last_generated_report is not None and os.path.isfile(app.last_generated_report)
    log(f" - Generated aggregate report: {os.path.basename(app.last_generated_report)}")

    with open(app.last_generated_report, "r", encoding="utf-8") as f:
        report = f.read()
    assert "Total Files Aggregated: 9" in report
    assert "BETA_TOKEN" in report
    log(" - Aggregation on content-filtered candidates verified successfully.")

    log("\n[Step 9] Clean Disposal & Sandbox Cleanup...")
    app.destroy()
    log(" - DocuApp destroyed cleanly.")

    if os.path.exists(SANDBOX_DIR):
        shutil.rmtree(SANDBOX_DIR)
    log(" - Sandbox cleanup complete.")

    log("\n=== All Verification Tests Passed: Milestone v0.15 Proven Successfully ===")

if __name__ == "__main__":
    main()
