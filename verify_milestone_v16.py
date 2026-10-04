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
from src.utils.file_scanner import scan_directory

RESULTS_DIR = os.path.join(BASE_DIR, "results", "v0.16")
LOG_FILE = os.path.join(RESULTS_DIR, "operational_log.txt")
SANDBOX_DIR = os.path.join(BASE_DIR, "scratch_sandbox_v16")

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
        f.write("=== DOCU Milestone v0.16 Verification Log (Comma-Delimited Multi-Term Search) ===\n")
        f.write(f"Timestamp: {datetime.datetime.now().isoformat()}\n")
        f.write(f"Python: {sys.version}\n\n")

    log("[Step 1] Creating sandbox environment with target keywords ('cam', 'cin')...")
    if os.path.exists(SANDBOX_DIR):
        shutil.rmtree(SANDBOX_DIR)
    os.makedirs(SANDBOX_DIR, exist_ok=True)

    # Root files:
    # Contains 'cam': camera.js, cam_rig.py
    # Contains 'cin': cinematic.js, cinema_room.js
    # Other: player.js, settings.json, audio_manager.js
    root_files = {
        "camera.js": "// camera module\nfunction initCamera() {}\n",
        "cinematic.js": "// cinematic manager\nfunction playCinematic() {}\n",
        "cam_rig.py": "# camera rig python\ndef rig(): pass\n",
        "cinema_room.js": "// cinema room scene\nconst ROOM = 'cinema';\n",
        "player.js": "// player controller\nfunction move() {}\n",
        "settings.json": '{"theme": "dark"}\n',
        "audio_manager.js": "// audio sound track\nfunction playSound() {}\n",
    }
    for fname, content in root_files.items():
        with open(os.path.join(SANDBOX_DIR, fname), "w", encoding="utf-8") as f:
            f.write(content)

    # Subfolder: cinematics/
    # Contains 'cin' in path, shot_01.js, webcam.js (contains 'cam')
    sub_cin = os.path.join(SANDBOX_DIR, "cinematics")
    os.makedirs(sub_cin, exist_ok=True)
    with open(os.path.join(sub_cin, "shot_01.js"), "w", encoding="utf-8") as f:
        f.write("// cutscene shot 1\n")
    with open(os.path.join(sub_cin, "webcam.js"), "w", encoding="utf-8") as f:
        f.write("// webcam feed handler\n")

    # Subfolder: tools/
    # cin_parser.js (contains 'cin'), generic_tool.js (unrelated)
    sub_tools = os.path.join(SANDBOX_DIR, "tools")
    os.makedirs(sub_tools, exist_ok=True)
    with open(os.path.join(sub_tools, "cin_parser.js"), "w", encoding="utf-8") as f:
        f.write("// cinema parser\n")
    with open(os.path.join(sub_tools, "generic_tool.js"), "w", encoding="utf-8") as f:
        f.write("// generic utility\n")

    total_created = 11
    log(f" - Sandbox populated with {total_created} files.")

    log("\n[Step 2] Testing collect_files_for_aggregation with comma-delimited queries...")
    # Exact user query: "cam, cin"
    matched_cam_cin = collect_files_for_aggregation(SANDBOX_DIR, search_query="cam, cin")
    cam_cin_names = [f["name"] for f in matched_cam_cin]
    log(f" - Query 'cam, cin' returned {len(matched_cam_cin)} files: {cam_cin_names}")
    # Expected:
    # 'camera.js' (cam), 'cinematic.js' (cin), 'cam_rig.py' (cam), 'cinema_room.js' (cin),
    # 'shot_01.js' (in cinematics/ path), 'webcam.js' (cam + in cinematics/ path),
    # 'cin_parser.js' (cin)
    # Total = 7 files. Unrelated files excluded: player.js, settings.json, audio_manager.js, generic_tool.js
    assert len(matched_cam_cin) == 7, f"Expected 7 files, got {len(matched_cam_cin)}"
    assert "player.js" not in cam_cin_names
    assert "settings.json" not in cam_cin_names
    assert "audio_manager.js" not in cam_cin_names
    assert "generic_tool.js" not in cam_cin_names
    log(" - Comma-delimited OR logic verified: files matching 'cam' OR 'cin' included; unrelated excluded.")

    log("\n[Step 3] Testing case-insensitivity, trailing commas, and whitespace trimming...")
    # "  CAM ,   CIN  "
    matched_spaces = collect_files_for_aggregation(SANDBOX_DIR, search_query="  CAM ,   CIN  ")
    assert len(matched_spaces) == 7, f"Expected 7 files for whitespace/case-insensitive query, got {len(matched_spaces)}"
    log(" - Case-insensitivity and whitespace trimming verified.")

    # "cam, " (user typing next term)
    matched_trailing = collect_files_for_aggregation(SANDBOX_DIR, search_query="cam, ")
    cam_names = [f["name"] for f in matched_trailing]
    # Expected only files matching 'cam': camera.js, cam_rig.py, webcam.js (3 files)
    log(f" - Query 'cam, ' returned {len(matched_trailing)} files: {cam_names}")
    assert len(matched_trailing) == 3, f"Expected 3 files for 'cam, ', got {len(matched_trailing)}"
    log(" - Trailing comma handling verified.")

    # Three terms: "cam, cin, audio"
    matched_tri = collect_files_for_aggregation(SANDBOX_DIR, search_query="cam, cin, audio")
    log(f" - Query 'cam, cin, audio' returned {len(matched_tri)} files.")
    assert len(matched_tri) == 8, f"Expected 8 files (including audio_manager.js), got {len(matched_tri)}"
    assert "audio_manager.js" in [f["name"] for f in matched_tri]
    log(" - Multi-token (3+ items) comma-delimited search verified.")

    log("\n[Step 4] Testing scan_directory utility parity...")
    scanned_cam_cin = scan_directory(SANDBOX_DIR, search_query="cam, cin")
    assert len(scanned_cam_cin) == 7, f"Expected 7 files in scan_directory, got {len(scanned_cam_cin)}"
    log(" - scan_directory parity confirmed.")

    log("\n[Step 5] Initializing DocuApp and verifying live GUI comma-delimited search...")
    app = DocuApp(target_dir=SANDBOX_DIR)
    app.update()

    # Verify placeholder text
    assert "cam, cin" in app.entry_search.cget("placeholder_text")
    log(" - Entry placeholder verified: informs user of comma-delimited support.")

    # Enter user query: "cam, cin"
    app.entry_search.delete(0, "end")
    app.entry_search.insert(0, "cam, cin")
    app.refresh_file_list()
    app.update()

    gui_count = len(app.scanned_candidates)
    log(f" - Live Treeview populated with {gui_count} files for search 'cam, cin'.")
    assert gui_count == 7, f"Expected 7 candidates in GUI, got {gui_count}"
    assert "7/7 selected" in app.lbl_checklist_title.cget("text")
    assert "Search: 'cam, cin'" in app.lbl_status.cget("text")
    log(" - GUI live filtering and status display confirmed.")

    log("\n[Step 6] Testing combination of comma-delimited Search with JS Type filter...")
    # Select JS filter (should exclude cam_rig.py)
    app.type_var.set("JS")
    app.refresh_file_list()
    app.update()

    js_cam_cin_count = len(app.scanned_candidates)
    js_names = [f["name"] for f in app.scanned_candidates]
    log(f" - JS files matching 'cam, cin': {js_cam_cin_count} files: {js_names}")
    assert js_cam_cin_count == 6, f"Expected 6 JS files, got {js_cam_cin_count}"
    assert "cam_rig.py" not in js_names
    log(" - Combined JS type filter + comma-delimited search verified.")

    log("\n[Step 7] Testing aggregation with comma-delimited search filter...")
    app._execute_aggregation()
    assert app.has_aggregated is True
    assert app.last_generated_report is not None and os.path.isfile(app.last_generated_report)
    log(f" - Generated aggregate report: {os.path.basename(app.last_generated_report)}")

    with open(app.last_generated_report, "r", encoding="utf-8") as f:
        report = f.read()
    assert "Total Files Aggregated: 6" in report
    assert "camera.js" in report
    assert "cinematic.js" in report
    assert "cam_rig.py" not in report
    log(" - Report generated with correct comma-delimited file set.")

    log("\n[Step 8] Clean Disposal & Sandbox Cleanup...")
    app.destroy()
    log(" - DocuApp destroyed cleanly.")

    if os.path.exists(SANDBOX_DIR):
        shutil.rmtree(SANDBOX_DIR)
    log(" - Sandbox cleanup complete.")

    log("\n=== All Verification Tests Passed: Milestone v0.16 Proven Successfully ===")

if __name__ == "__main__":
    main()
