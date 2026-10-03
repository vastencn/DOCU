import os
import sys
import shutil
import datetime
import gc
import tracemalloc

sys.path.insert(0, r"E:\DOCU")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from src.utils.aggregator import collect_files_for_aggregation, create_aggregate_file
from src.ui.app import FileBrowserApp
from src.ui.aggregate_modal import AggregateModal, FolderNode

def run_diagnostics():
    log_lines = []
    log_lines.append("=== DOCU Milestone v0.11 Verification Log (Collapsible Folder Tree & Checkboxes) ===")
    log_lines.append(f"Timestamp: {datetime.datetime.now().isoformat()}")
    log_lines.append(f"Python: {sys.version}")

    sandbox_dir = os.path.join(r"E:\DOCU", "test_sandbox_v11")
    if os.path.exists(sandbox_dir):
        shutil.rmtree(sandbox_dir, ignore_errors=True)
    
    # Create structured directory tree
    # sandbox/
    # ├── root_file.js
    # ├── components/
    # │   ├── Button.js
    # │   ├── Modal.js
    # │   └── sub/
    # │       └── Helper.js
    # └── utils/
    #     └── math.js
    os.makedirs(os.path.join(sandbox_dir, "components", "sub"), exist_ok=True)
    os.makedirs(os.path.join(sandbox_dir, "utils"), exist_ok=True)

    files_to_create = {
        os.path.join(sandbox_dir, "root_file.js"): "// ROOT_PAYLOAD_V11\nfunction rootMain() { return 1; }",
        os.path.join(sandbox_dir, "components", "Button.js"): "// BUTTON_PAYLOAD_V11\nfunction renderButton() { return 2; }",
        os.path.join(sandbox_dir, "components", "Modal.js"): "// MODAL_PAYLOAD_V11\nfunction renderModal() { return 3; }",
        os.path.join(sandbox_dir, "components", "sub", "Helper.js"): "// HELPER_PAYLOAD_V11\nfunction subHelper() { return 4; }",
        os.path.join(sandbox_dir, "utils", "math.js"): "// MATH_PAYLOAD_V11\nfunction calculateMath() { return 5; }",
    }

    for path, content in files_to_create.items():
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    log_lines.append(f"\n[Step 1] Created {len(files_to_create)} structured test files in sandbox:")
    for p in files_to_create:
        log_lines.append(f" - {os.path.relpath(p, sandbox_dir)}")

    # Initialize CustomTkinter UI in headless-compatible Tk test mode
    app = FileBrowserApp(initial_dir=sandbox_dir)
    app.update()

    modal = AggregateModal(app, target_dir=sandbox_dir)
    modal.update()

    # Step 2: Validate UI Titles and Initial Checklist Tree Structure
    log_lines.append("\n[Step 2] Testing UI Title and Tree Construction:")
    title_text = modal.lbl_checklist_title.cget("text")
    log_lines.append(f" - Checklist Title: '{title_text}'")
    assert "Files to Aggregate" in title_text, f"Title mismatch: got '{title_text}'"
    assert "5/5 selected" in title_text, f"Expected 5/5 selected, got '{title_text}'"

    # Find folder nodes
    nodes_by_name = {node.name: node for node in modal.all_folder_nodes}
    log_lines.append(f" - Rendered Folder Nodes: {list(nodes_by_name.keys())}")
    assert "[Root Files]" in nodes_by_name, "Missing [Root Files] node"
    assert "components" in nodes_by_name, "Missing 'components' node"
    assert "sub" in nodes_by_name, "Missing 'sub' node"
    assert "utils" in nodes_by_name, "Missing 'utils' node"

    # Step 3: Test Collapse & Expand Toggles
    log_lines.append("\n[Step 3] Testing Folder Collapse and Expand Toggling:")
    comp_node = nodes_by_name["components"]
    assert comp_node.is_expanded == True, "components node should start expanded"
    assert comp_node.btn_toggle.cget("text") == "▼"

    # Collapse components node
    modal._toggle_folder_collapse(comp_node)
    modal.update()
    assert comp_node.is_expanded == False, "components node should be collapsed"
    assert comp_node.btn_toggle.cget("text") == "▶"
    log_lines.append(" - Single node collapse verified (is_expanded=False, toggle button='▶').")

    # Re-expand components node
    modal._toggle_folder_collapse(comp_node)
    modal.update()
    assert comp_node.is_expanded == True, "components node should be expanded"
    assert comp_node.btn_toggle.cget("text") == "▼"
    log_lines.append(" - Single node expand verified (is_expanded=True, toggle button='▼').")

    # Test Global Collapse and Expand
    modal.collapse_all_folders()
    modal.update()
    for n in modal.all_folder_nodes:
        assert n.is_expanded == False, f"Node {n.name} failed to collapse all"
        assert n.btn_toggle.cget("text") == "▶"
    log_lines.append(" - Global 'Collapse' button verified across all folder nodes.")

    modal.expand_all_folders()
    modal.update()
    for n in modal.all_folder_nodes:
        assert n.is_expanded == True, f"Node {n.name} failed to expand all"
        assert n.btn_toggle.cget("text") == "▼"
    log_lines.append(" - Global 'Expand' button verified across all folder nodes.")

    # Step 4: Test Deselect and Select while Collapsed
    log_lines.append("\n[Step 4] Testing Folder Checkbox Selection While Collapsed:")
    modal.collapse_all_folders()
    modal.update()

    # Unselect 'components' while collapsed
    comp_node.var.set(False)
    modal._on_folder_checkbox_toggled(comp_node)
    modal.update()

    btn_path = os.path.join(sandbox_dir, "components", "Button.js")
    modal_path = os.path.join(sandbox_dir, "components", "Modal.js")
    helper_path = os.path.join(sandbox_dir, "components", "sub", "Helper.js")
    root_path = os.path.join(sandbox_dir, "root_file.js")
    math_path = os.path.join(sandbox_dir, "utils", "math.js")

    assert modal.checkbox_vars[btn_path].get() == False, "Button.js should be unchecked"
    assert modal.checkbox_vars[modal_path].get() == False, "Modal.js should be unchecked"
    assert modal.checkbox_vars[helper_path].get() == False, "Helper.js should be unchecked"
    assert modal.checkbox_vars[root_path].get() == True, "root_file.js should remain checked"
    assert modal.checkbox_vars[math_path].get() == True, "math.js should remain checked"
    assert "2/5 selected" in modal.lbl_checklist_title.cget("text")
    log_lines.append(" - Unselecting folder while collapsed successfully unchecks all descendant files & subfolders (2/5 selected).")

    # Select 'components' back while collapsed
    comp_node.var.set(True)
    modal._on_folder_checkbox_toggled(comp_node)
    modal.update()

    assert modal.checkbox_vars[btn_path].get() == True, "Button.js should be re-checked"
    assert modal.checkbox_vars[modal_path].get() == True, "Modal.js should be re-checked"
    assert modal.checkbox_vars[helper_path].get() == True, "Helper.js should be re-checked"
    assert "5/5 selected" in modal.lbl_checklist_title.cget("text")
    log_lines.append(" - Selecting folder while collapsed successfully selects all descendant files & subfolders (5/5 selected).")

    # Step 5: Test 'Break It Open' - Individual File Selection When Expanded
    log_lines.append("\n[Step 5] Testing Individual File Selection ('Break It Open'):")
    modal.expand_all_folders()
    modal.update()

    # Uncheck just Modal.js
    modal.checkbox_vars[modal_path].set(False)
    modal._on_file_checkbox_toggled(comp_node)
    modal.update()

    assert modal.checkbox_vars[modal_path].get() == False, "Modal.js should be False"
    assert modal.checkbox_vars[btn_path].get() == True, "Button.js should remain True"
    assert modal.checkbox_vars[helper_path].get() == True, "Helper.js should remain True"
    assert comp_node.var.get() == False, "components folder var should reflect partial unchecked state"
    assert "4/5 selected" in modal.lbl_checklist_title.cget("text")
    log_lines.append(" - Expanded individual uncheck verified: parent folder indicates unchecked state; sibling files untouched (4/5 selected).")

    # Re-check Modal.js
    modal.checkbox_vars[modal_path].set(True)
    modal._on_file_checkbox_toggled(comp_node)
    modal.update()
    assert comp_node.var.get() == True, "components folder var should automatically turn True when all children are checked"
    assert "5/5 selected" in modal.lbl_checklist_title.cget("text")
    log_lines.append(" - Expanded individual check verified: parent folder turns True when all children checked (5/5 selected).")

    # Step 6: Test Folder Selection When Not Collapsed
    log_lines.append("\n[Step 6] Testing Folder Selection While Expanded:")
    utils_node = nodes_by_name["utils"]
    utils_node.var.set(False)
    modal._on_folder_checkbox_toggled(utils_node)
    modal.update()

    assert modal.checkbox_vars[math_path].get() == False, "math.js in utils should be unchecked"
    assert "4/5 selected" in modal.lbl_checklist_title.cget("text")
    log_lines.append(" - Unselecting folder while expanded instantly triggers all files in that folder to unselect (4/5 selected).")

    # Step 7: Test Aggregation Report Execution (Respects Exclusions)
    log_lines.append("\n[Step 7] Testing _execute_aggregation() with Excluded Files:")
    modal._execute_aggregation()
    modal.update()

    preview_output = modal.txt_preview.get("1.0", "end-1c")
    assert "ROOT_PAYLOAD_V11" in preview_output, "root_file.js missing from report!"
    assert "BUTTON_PAYLOAD_V11" in preview_output, "Button.js missing from report!"
    assert "MODAL_PAYLOAD_V11" in preview_output, "Modal.js missing from report!"
    assert "HELPER_PAYLOAD_V11" in preview_output, "Helper.js missing from report!"
    assert "MATH_PAYLOAD_V11" not in preview_output, "math.js was excluded but appears in report!"
    assert "4 files" in modal.lbl_status.cget("text"), f"Status text mismatch: {modal.lbl_status.cget('text')}"
    log_lines.append(" - Aggregate report verified: math.js excluded; all 4 selected files compiled properly into report.")

    # Step 8: Clean Memory & Widget Destruction
    log_lines.append("\n[Step 8] Testing Widget Destruction & Memory Disposal:")
    modal.destroy()
    app.destroy()
    gc.collect()
    log_lines.append(" - Modal and App destroyed cleanly.")

    # Cleanup sandbox
    if os.path.exists(sandbox_dir):
        shutil.rmtree(sandbox_dir, ignore_errors=True)
        log_lines.append(" - Sandbox cleanup complete.")

    log_lines.append("\n=== All Verification Tests Passed: Milestone v0.11 Proven Successfully ===")

    res_dir = r"E:\DOCU\results\v0.11"
    os.makedirs(res_dir, exist_ok=True)
    log_file = os.path.join(res_dir, "operational_log.txt")
    with open(log_file, "w", encoding="utf-8") as lf:
        lf.write("\n".join(log_lines))
    print(f"Operational log written to {log_file}")
    for line in log_lines:
        print(line)

if __name__ == "__main__":
    run_diagnostics()
