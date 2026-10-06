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

RESULTS_DIR = os.path.join(BASE_DIR, "results", "v0.18")
LOG_FILE = os.path.join(RESULTS_DIR, "operational_log.txt")
SANDBOX_DIR = os.path.join(BASE_DIR, "scratch_sandbox_v18")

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
        f.write("=== DOCU Milestone v0.18 Verification Log (Tree State Preservation on Aggregation) ===\n")
        f.write(f"Timestamp: {datetime.datetime.now().isoformat()}\n")
        f.write(f"Python: {sys.version}\n\n")

    log("[Step 1] Creating multi-level nested sandbox environment...")
    if os.path.exists(SANDBOX_DIR):
        shutil.rmtree(SANDBOX_DIR)
    os.makedirs(SANDBOX_DIR, exist_ok=True)

    # Root files
    with open(os.path.join(SANDBOX_DIR, "root_a.js"), "w", encoding="utf-8") as f:
        f.write("// root a\n")
    with open(os.path.join(SANDBOX_DIR, "root_b.js"), "w", encoding="utf-8") as f:
        f.write("// root b\n")

    # components/
    comp_dir = os.path.join(SANDBOX_DIR, "components")
    os.makedirs(comp_dir, exist_ok=True)
    with open(os.path.join(comp_dir, "button.js"), "w", encoding="utf-8") as f:
        f.write("// button\n")
    with open(os.path.join(comp_dir, "modal.js"), "w", encoding="utf-8") as f:
        f.write("// modal\n")

    # components/widgets/
    widgets_dir = os.path.join(comp_dir, "widgets")
    os.makedirs(widgets_dir, exist_ok=True)
    with open(os.path.join(widgets_dir, "slider.js"), "w", encoding="utf-8") as f:
        f.write("// slider\n")

    # utils/
    utils_dir = os.path.join(SANDBOX_DIR, "utils")
    os.makedirs(utils_dir, exist_ok=True)
    with open(os.path.join(utils_dir, "helper.js"), "w", encoding="utf-8") as f:
        f.write("// helper\n")
    with open(os.path.join(utils_dir, "format.js"), "w", encoding="utf-8") as f:
        f.write("// format\n")

    log(" - Sandbox populated with 7 files across root and nested subfolders.")

    log("\n[Step 2] Launching DocuApp in sandbox mode...")
    app = DocuApp(target_dir=SANDBOX_DIR)
    app.withdraw()
    app.update()

    initial_states = app._get_tree_folder_states()
    log(f" - Initial folder states upon startup: {initial_states}")
    # All folders initially expanded
    assert initial_states.get(".") is True
    assert initial_states.get("components") is True
    assert initial_states.get("utils") is True

    log("\n[Step 3] Collapsing specific folders ('components' and '[Root Files]') while keeping 'utils' expanded...")
    # Find tree items and collapse components and root
    for item_id in app.tree.get_children():
        vals = app.tree.item(item_id, "values")
        if vals and vals[1] == "folder":
            f_key = vals[0]
            if f_key in [".", "components"]:
                app.tree.item(item_id, open=False)
            elif f_key == "utils":
                app.tree.item(item_id, open=True)

    app.update()
    configured_states = app._get_tree_folder_states()
    log(f" - Configured folder states before aggregation: {configured_states}")
    assert configured_states.get(".") is False, "Root files should be collapsed."
    assert configured_states.get("components") is False, "components folder should be collapsed."
    assert configured_states.get("utils") is True, "utils folder should be expanded."

    log("\n[Step 4] Executing aggregation and verifying tree state is PRESERVED (not expanded)...")
    app._execute_aggregation()
    app.update()

    assert app.has_aggregated is True, "Aggregation should be marked complete."
    assert app.last_generated_report is not None and os.path.exists(app.last_generated_report)
    log(f" - Aggregate report generated: {os.path.basename(app.last_generated_report)}")

    post_agg_states = app._get_tree_folder_states()
    log(f" - Folder states after aggregation: {post_agg_states}")

    # VERIFY CRITICAL USER REQUIREMENT:
    # Folders that were collapsed MUST REMAIN COLLAPSED.
    # Folders that were open MUST REMAIN OPEN.
    assert post_agg_states.get(".") is False, "REGRESSION: [Root Files] was forcibly expanded on aggregation!"
    assert post_agg_states.get("components") is False, "REGRESSION: 'components' was forcibly expanded on aggregation!"
    assert post_agg_states.get("utils") is True, "'utils' folder should remain expanded!"
    log(" - SUCCESS: Tree remained in exact configured state without expanding full tree.")

    log("\n[Step 5] Testing disk file mutation (new file added) and re-aggregation...")
    with open(os.path.join(utils_dir, "new_feature.js"), "w", encoding="utf-8") as f:
        f.write("// new feature\n")

    # Aggregating with new file on disk
    app._execute_aggregation()
    app.update()

    post_mutation_states = app._get_tree_folder_states()
    log(f" - Folder states after disk mutation and re-aggregation: {post_mutation_states}")
    assert post_mutation_states.get(".") is False, "REGRESSION: [Root Files] expanded after disk mutation rescan!"
    assert post_mutation_states.get("components") is False, "REGRESSION: 'components' expanded after disk mutation rescan!"
    assert post_mutation_states.get("utils") is True, "'utils' folder should remain expanded."
    log(" - SUCCESS: State preservation verified even when files on disk change.")

    log("\n[Step 6] Cleaning up sandbox environment...")
    app.destroy()
    if os.path.exists(SANDBOX_DIR):
        shutil.rmtree(SANDBOX_DIR)
    log(" - Clean destruction and sandbox removal complete.")

    log("\n=== All Verification Tests Passed: Milestone v0.18 Proven Successfully ===")

if __name__ == "__main__":
    main()
