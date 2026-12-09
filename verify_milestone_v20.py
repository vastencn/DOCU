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

RESULTS_DIR = os.path.join(BASE_DIR, "results", "v0.20")
LOG_FILE = os.path.join(RESULTS_DIR, "operational_log.txt")
SANDBOX_DIR = os.path.join(BASE_DIR, "scratch_sandbox_v20")

def log(msg: str):
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode("ascii", errors="replace").decode("ascii"))
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

def _sync_tree_from_vars(app: DocuApp):
    """Helper to sync Treeview check characters after programmatic var changes."""
    def _sync(item_id: str):
        vals = app.tree.item(item_id, "values")
        if vals and len(vals) >= 2 and vals[1] == "file":
            p = vals[0]
            checked = app.checkbox_vars[p].get()
            txt = app.tree.item(item_id, "text")
            char = "☑" if checked else "☐"
            if txt.startswith("☑") or txt.startswith("☐"):
                app.tree.item(item_id, text=char + txt[1:])
            return checked
        children = app.tree.get_children(item_id)
        if not children:
            return True
        all_ch = True
        for ch in children:
            if not _sync(ch):
                all_ch = False
        txt = app.tree.item(item_id, "text")
        char = "☑" if all_ch else "☐"
        if txt.startswith("☑") or txt.startswith("☐"):
            app.tree.item(item_id, text=char + txt[1:])
        return all_ch

    for root_id in app.tree.get_children():
        _sync(root_id)
    app._update_counter_from_vars()

def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write("=== DOCU Milestone v0.20 Verification Log (No Auto-Select on Edit/Create) ===\n")
        f.write(f"Timestamp: {datetime.datetime.now().isoformat()}\n")
        f.write(f"Python: {sys.version}\n\n")

    log("[Step 1] Creating sandbox environment...")
    if os.path.exists(SANDBOX_DIR):
        shutil.rmtree(SANDBOX_DIR)
    os.makedirs(os.path.join(SANDBOX_DIR, "sub"), exist_ok=True)

    f_checked = os.path.normpath(os.path.join(SANDBOX_DIR, "existing_checked.js"))
    f_unchecked = os.path.normpath(os.path.join(SANDBOX_DIR, "existing_unchecked.js"))
    f_sub_checked = os.path.normpath(os.path.join(SANDBOX_DIR, "sub", "sub_checked.js"))
    f_sub_unchecked = os.path.normpath(os.path.join(SANDBOX_DIR, "sub", "sub_unchecked.js"))

    with open(f_checked, "w", encoding="utf-8") as f:
        f.write("// existing checked\n")
    with open(f_unchecked, "w", encoding="utf-8") as f:
        f.write("// existing unchecked\n")
    with open(f_sub_checked, "w", encoding="utf-8") as f:
        f.write("// sub checked MARKER_V20\n")
    with open(f_sub_unchecked, "w", encoding="utf-8") as f:
        f.write("// sub unchecked\n")

    app = DocuApp(target_dir=SANDBOX_DIR)
    app.withdraw()
    app.update()

    # Uncheck the two unchecked files
    app.checkbox_vars[f_unchecked].set(False)
    app.checkbox_vars[f_sub_unchecked].set(False)
    _sync_tree_from_vars(app)
    app.update()
    log(" - Initial selection configured: 2 checked, 2 unchecked.")

    log("\n[Step 2] Testing external file CREATION followed by _execute_aggregation()...")
    f_brand_new = os.path.normpath(os.path.join(SANDBOX_DIR, "brand_new.js"))
    f_new_sub = os.path.normpath(os.path.join(SANDBOX_DIR, "sub", "new_sub.js"))
    with open(f_brand_new, "w", encoding="utf-8") as f:
        f.write("// brand new file created externally\n")
    with open(f_new_sub, "w", encoding="utf-8") as f:
        f.write("// new sub file created externally\n")

    app._execute_aggregation()
    app.update()

    assert app.checkbox_vars[f_checked].get() is True, "existing_checked.js should remain checked"
    assert app.checkbox_vars[f_sub_checked].get() is True, "sub_checked.js should remain checked"
    assert app.checkbox_vars[f_unchecked].get() is False, "existing_unchecked.js should remain unchecked"
    assert app.checkbox_vars[f_sub_unchecked].get() is False, "sub_unchecked.js should remain unchecked"
    assert app.checkbox_vars[f_brand_new].get() is False, "REGRESSION: brand_new.js was auto-selected!"
    assert app.checkbox_vars[f_new_sub].get() is False, "REGRESSION: new_sub.js was auto-selected!"

    with open(app.last_generated_report, "r", encoding="utf-8") as rf:
        rep = rf.read()
    assert "brand_new.js" not in rep, "brand_new.js must not be in aggregate report"
    assert "new_sub.js" not in rep, "new_sub.js must not be in aggregate report"
    assert "existing_checked.js" in rep
    assert "sub_checked.js" in rep
    log(" - PASS: Externally created files were NOT auto-selected on aggregation.")

    log("\n[Step 3] Testing external file EDIT & CREATION followed by Rescan (refresh_file_list)...")
    with open(f_unchecked, "w", encoding="utf-8") as f:
        f.write("// edited externally by another program\n")
    f_another_new = os.path.normpath(os.path.join(SANDBOX_DIR, "another_new.js"))
    with open(f_another_new, "w", encoding="utf-8") as f:
        f.write("// another new file\n")

    app.refresh_file_list()
    app.update()

    assert app.checkbox_vars[f_checked].get() is True, "existing_checked.js should stay checked after Rescan"
    assert app.checkbox_vars[f_sub_checked].get() is True, "sub_checked.js should stay checked after Rescan"
    assert app.checkbox_vars[f_unchecked].get() is False, "REGRESSION: edited existing_unchecked.js was auto-selected on Rescan!"
    assert app.checkbox_vars[f_sub_unchecked].get() is False, "REGRESSION: sub_unchecked.js was auto-selected on Rescan!"
    assert app.checkbox_vars[f_brand_new].get() is False, "brand_new.js should stay unchecked after Rescan"
    assert app.checkbox_vars[f_new_sub].get() is False, "new_sub.js should stay unchecked after Rescan"
    assert app.checkbox_vars[f_another_new].get() is False, "REGRESSION: another_new.js was auto-selected on Rescan!"

    # Verify folder tree nodes show ☐ when not all children are checked
    for root_id in app.tree.get_children():
        txt = app.tree.item(root_id, "text")
        assert txt.startswith("☐"), f"Folder node '{txt}' should show ☐ when it has unchecked children!"
    log(" - PASS: Externally edited and created files were NOT auto-selected on Rescan; folder checkboxes synced.")

    log("\n[Step 4] Testing external EDIT causing file to newly match Contains filter...")
    app.entry_contains.delete(0, "end")
    app.entry_contains.insert(0, "MARKER_V20")
    app._on_contains_search()
    app.update()

    # Initially only sub_checked.js matches MARKER_V20
    assert len(app.scanned_candidates) == 1
    assert app.checkbox_vars[f_sub_checked].get() is True

    # Now an external program edits existing_unchecked.js to contain MARKER_V20
    with open(f_unchecked, "w", encoding="utf-8") as f:
        f.write("// edited externally to include MARKER_V20\n")

    app._execute_aggregation()
    app.update()

    assert len(app.scanned_candidates) == 2, "Edited file should now appear in Contains candidates"
    assert app.checkbox_vars[f_sub_checked].get() is True, "sub_checked.js should remain checked"
    assert app.checkbox_vars[f_unchecked].get() is False, "REGRESSION: newly matching edited file was auto-selected!"

    app.refresh_file_list()
    app.update()
    assert app.checkbox_vars[f_unchecked].get() is False, "REGRESSION: newly matching edited file was auto-selected on Rescan!"
    log(" - PASS: Externally edited file matching active Contains filter was NOT auto-selected.")

    log("\n[Step 5] Clean disposal and sandbox cleanup...")
    app.destroy()
    if os.path.exists(SANDBOX_DIR):
        shutil.rmtree(SANDBOX_DIR)
    log(" - Sandbox cleanup complete.")

    log("\n=== All Verification Tests Passed: Milestone v0.20 Proven Successfully ===")

if __name__ == "__main__":
    main()
