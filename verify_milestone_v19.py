import os
import sys
import shutil
import json
import datetime
import customtkinter as ctk

# Ensure root is on path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from src.ui.app import DocuApp

RESULTS_DIR = os.path.join(BASE_DIR, "results", "v0.19")
LOG_FILE = os.path.join(RESULTS_DIR, "operational_log.txt")
SANDBOX_A = os.path.join(BASE_DIR, "scratch_sandbox_v19_A")
SANDBOX_B = os.path.join(BASE_DIR, "scratch_sandbox_v19_B")
TEMPLATES_SANDBOX = os.path.join(BASE_DIR, "scratch_sandbox_v19_templates")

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
        f.write("=== DOCU Milestone v0.19 Verification Log (Folder Selection Templates) ===\n")
        f.write(f"Timestamp: {datetime.datetime.now().isoformat()}\n")
        f.write(f"Python: {sys.version}\n\n")

    log("[Step 1] Creating multi-directory test environments (Sandbox A & B)...")
    for d in [SANDBOX_A, SANDBOX_B, TEMPLATES_SANDBOX]:
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)

    # Populate Sandbox A (Engine & Tools)
    os.makedirs(os.path.join(SANDBOX_A, "core"), exist_ok=True)
    os.makedirs(os.path.join(SANDBOX_A, "tools"), exist_ok=True)
    with open(os.path.join(SANDBOX_A, "index.js"), "w", encoding="utf-8") as f:
        f.write("// index A\n")
    with open(os.path.join(SANDBOX_A, "core", "engine.js"), "w", encoding="utf-8") as f:
        f.write("// engine A\n")
    with open(os.path.join(SANDBOX_A, "core", "renderer.js"), "w", encoding="utf-8") as f:
        f.write("// renderer A\n")
    with open(os.path.join(SANDBOX_A, "tools", "parser.js"), "w", encoding="utf-8") as f:
        f.write("// parser A\n")

    # Populate Sandbox B (Modules & Server)
    os.makedirs(os.path.join(SANDBOX_B, "modules"), exist_ok=True)
    with open(os.path.join(SANDBOX_B, "server.js"), "w", encoding="utf-8") as f:
        f.write("// server B\n")
    with open(os.path.join(SANDBOX_B, "modules", "auth.js"), "w", encoding="utf-8") as f:
        f.write("// auth B\n")
    with open(os.path.join(SANDBOX_B, "modules", "database.js"), "w", encoding="utf-8") as f:
        f.write("// db B\n")

    log(" - Sandbox A created with 4 files across 'core' and 'tools'.")
    log(" - Sandbox B created with 3 files across 'modules'.")

    log("\n[Step 2] Initializing DocuApp targeting Sandbox A...")
    app = DocuApp(target_dir=SANDBOX_A, templates_dir=TEMPLATES_SANDBOX)
    app.withdraw()
    app.update()

    initial_candidates = app.scanned_candidates
    log(f" - Scanned {len(initial_candidates)} files in Sandbox A.")
    assert len(initial_candidates) == 4

    log("\n[Step 3] Selecting specific files and saving as template 'Engine_Core'...")
    # Uncheck tools/parser.js
    parser_path = os.path.normpath(os.path.join(SANDBOX_A, "tools", "parser.js"))
    for p, var in app.checkbox_vars.items():
        if os.path.normpath(p).lower() == parser_path.lower():
            var.set(False)

    app._update_counter_from_vars()
    app._sync_all_folder_checkboxes() if hasattr(app, "_sync_all_folder_checkboxes") else None

    # Save selection as template
    saved_tpl_path = app.save_selection_as_template("Engine_Core")
    assert saved_tpl_path is not None and os.path.exists(saved_tpl_path)
    log(f" - Saved template file: {saved_tpl_path}")

    with open(saved_tpl_path, "r", encoding="utf-8") as tf:
        tpl_data = json.load(tf)
    assert tpl_data["name"] == "Engine_Core"
    assert os.path.normpath(tpl_data["target_dir"]).lower() == os.path.normpath(SANDBOX_A).lower()
    assert tpl_data["total_files"] == 3
    rel_paths = [r.replace("\\", "/") for r in tpl_data["selected_rel_paths"]]
    assert "tools/parser.js" not in rel_paths
    assert "core/engine.js" in rel_paths
    assert "core/renderer.js" in rel_paths
    assert "index.js" in rel_paths
    log(" - Verified template JSON data integrity.")

    log("\n[Step 4] Browsing to Sandbox B and saving second template 'Auth_Only'...")
    app.target_dir = os.path.normpath(SANDBOX_B)
    app.entry_folder.delete(0, "end")
    app.entry_folder.insert(0, app.target_dir)
    app.refresh_file_list()
    app.update()

    assert len(app.scanned_candidates) == 3
    # Uncheck server.js and database.js, keep auth.js checked
    auth_path = os.path.normpath(os.path.join(SANDBOX_B, "modules", "auth.js"))
    for p, var in app.checkbox_vars.items():
        if os.path.normpath(p).lower() != auth_path.lower():
            var.set(False)
        else:
            var.set(True)

    app.save_selection_as_template("Auth_Only")
    auth_tpl_path = os.path.join(TEMPLATES_SANDBOX, "Auth_Only.json")
    assert os.path.exists(auth_tpl_path)
    log(" - Saved template 'Auth_Only' in Sandbox B.")

    tpl_list = app._get_available_templates()
    log(f" - Discovered templates in dropdown: {tpl_list}")
    assert "Auth_Only" in tpl_list
    assert "Engine_Core" in tpl_list

    log("\n[Step 5] Cross-Directory Loading: Loading 'Engine_Core' while in Sandbox B...")
    # App is currently browsing Sandbox B.
    # Selecting 'Engine_Core' must automatically browse back to Sandbox A and apply selection!
    success = app.load_template("Engine_Core")
    app.update()
    assert success is True

    curr_target_norm = os.path.normpath(app.target_dir).lower()
    expected_norm = os.path.normpath(SANDBOX_A).lower()
    log(f" - Current App target_dir after load: {app.target_dir}")
    assert curr_target_norm == expected_norm, f"Expected {expected_norm}, got {curr_target_norm}"
    assert os.path.normpath(app.entry_folder.get().strip()).lower() == expected_norm

    # Check that selected files in app match the template
    selected_files = [p for p, v in app.checkbox_vars.items() if v.get()]
    log(f" - Selected files in app ({len(selected_files)}): {[os.path.basename(p) for p in selected_files]}")
    assert len(selected_files) == 3
    selected_basenames = {os.path.basename(p) for p in selected_files}
    assert "engine.js" in selected_basenames
    assert "renderer.js" in selected_basenames
    assert "index.js" in selected_basenames
    assert "parser.js" not in selected_basenames
    log(" - SUCCESS: Automatic folder switching and template selection verified.")

    log("\n[Step 6] Compiling aggregate from loaded template...")
    app._execute_aggregation()
    app.update()
    assert app.has_aggregated is True
    assert app.last_generated_report is not None and os.path.exists(app.last_generated_report)
    with open(app.last_generated_report, "r", encoding="utf-8") as rf:
        rep = rf.read()
    assert "engine.js" in rep
    assert "renderer.js" in rep
    assert "index.js" in rep
    assert "parser.js" not in rep
    log(f" - Report generated from template: {os.path.basename(app.last_generated_report)}")

    log("\n[Step 7] Deleting template file from disk and verifying dropdown synchronization...")
    os.remove(saved_tpl_path) # Delete Engine_Core.json
    assert not os.path.exists(saved_tpl_path)
    log(" - Deleted Engine_Core.json directly from disk.")

    app._refresh_template_dropdown()
    updated_tpls = app._get_available_templates()
    log(f" - Templates remaining in dropdown: {updated_tpls}")
    assert "Engine_Core" not in updated_tpls
    assert "Auth_Only" in updated_tpls
    log(" - SUCCESS: Dropdown dynamically reflects deletion of template files.")

    log("\n[Step 8] Clean disposal and sandbox cleanup...")
    app.destroy()
    for d in [SANDBOX_A, SANDBOX_B, TEMPLATES_SANDBOX]:
        if os.path.exists(d):
            shutil.rmtree(d)
    log(" - Clean destruction and sandbox removal complete.")

    log("\n=== All Verification Tests Passed: Milestone v0.19 Proven Successfully ===")

if __name__ == "__main__":
    main()
