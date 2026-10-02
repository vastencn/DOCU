import os
import sys
import shutil
import datetime

sys.path.insert(0, r"E:\DOCU")

from src.utils.aggregator import collect_files_for_aggregation, create_aggregate_file
from src.ui.app import FileBrowserApp
from src.ui.aggregate_modal import AggregateModal

def run_diagnostics():
    log_lines = []
    log_lines.append("=== DOCU Milestone v0.09 Verification Log (Exclusive .js Filter Verification) ===")
    log_lines.append(f"Timestamp: {datetime.datetime.now().isoformat()}")
    log_lines.append(f"Python: {sys.version}")

    sandbox_dir = os.path.join(r"E:\DOCU", "test_sandbox_v09")
    if os.path.exists(sandbox_dir):
        shutil.rmtree(sandbox_dir, ignore_errors=True)
    os.makedirs(os.path.join(sandbox_dir, "nested"), exist_ok=True)

    # Define test file matrix
    test_files = {
        os.path.join(sandbox_dir, "app_core.js"): "// Core JS File\nconsole.log('core');",
        os.path.join(sandbox_dir, "nested", "sub_module.js"): "// Nested JS File\nconst x = 42;",
        os.path.join(sandbox_dir, "esm_module.mjs"): "// MJS File\nexport const m = 1;",
        os.path.join(sandbox_dir, "nested", "helper.mjs"): "// Nested MJS File\nexport default {};",
        os.path.join(sandbox_dir, "commonjs.cjs"): "// CJS File\nmodule.exports = {};",
        os.path.join(sandbox_dir, "react_view.jsx"): "// JSX File\nconst Comp = () => null;",
        os.path.join(sandbox_dir, "config.json"): '{"app": "docu"}',
        os.path.join(sandbox_dir, "readme.txt"): "Text file notes."
    }

    try:
        # Write test files
        log_lines.append("\n[Step 1] Creating Test Matrix Files:")
        for fpath, content in test_files.items():
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(content)
            log_lines.append(f" - Created {os.path.relpath(fpath, sandbox_dir)}")

        # Step 2: Test aggregator collection engine directly
        log_lines.append("\n[Step 2] Testing collect_files_for_aggregation(file_type='JS'):")
        collected_js = collect_files_for_aggregation(sandbox_dir, file_type="JS", recursive=True)
        collected_names = [f["name"] for f in collected_js]
        collected_exts = {f["ext"] for f in collected_js}
        log_lines.append(f" - Collected files: {collected_names}")
        log_lines.append(f" - Extensions present: {collected_exts}")

        # Assertions for collection engine
        assert "app_core.js" in collected_names, "Error: app_core.js not collected!"
        assert "sub_module.js" in collected_names, "Error: nested sub_module.js not collected!"
        assert "esm_module.mjs" not in collected_names, "CRITICAL ERROR: esm_module.mjs was collected under JS filter!"
        assert "helper.mjs" not in collected_names, "CRITICAL ERROR: helper.mjs was collected under JS filter!"
        assert "commonjs.cjs" not in collected_names, "CRITICAL ERROR: commonjs.cjs was collected under JS filter!"
        assert "react_view.jsx" not in collected_names, "CRITICAL ERROR: react_view.jsx was collected under JS filter!"
        assert "config.json" not in collected_names, "CRITICAL ERROR: config.json was collected under JS filter!"
        assert "readme.txt" not in collected_names, "CRITICAL ERROR: readme.txt was collected under JS filter!"
        assert collected_exts == {".js"}, f"CRITICAL ERROR: Expected only {{'.js'}} extensions, got: {collected_exts}"
        log_lines.append(" - Direct collection assertions passed: Only exact .js files matched.")

        # Step 3: Test GUI AggregateModal with JS type selection
        log_lines.append("\n[Step 3] Testing AggregateModal UI with JS filter:")
        app = FileBrowserApp(initial_dir=sandbox_dir)
        app.update()

        modal = AggregateModal(app, target_dir=sandbox_dir)
        modal.update()

        # Switch to JS filter in UI
        modal.type_var.set("JS")
        modal.refresh_file_list()
        modal.update()

        ui_candidates = [item["name"] for item in modal.scanned_candidates]
        log_lines.append(f" - UI Candidate files: {ui_candidates}")
        assert "esm_module.mjs" not in ui_candidates, "CRITICAL ERROR: UI candidate list contains .mjs file!"
        assert "helper.mjs" not in ui_candidates, "CRITICAL ERROR: UI candidate list contains helper.mjs!"
        assert "app_core.js" in ui_candidates
        assert "sub_module.js" in ui_candidates
        assert len(ui_candidates) == 2, f"CRITICAL ERROR: Expected exactly 2 .js candidates, found {len(ui_candidates)}: {ui_candidates}"

        # Trigger aggregation
        modal._execute_aggregation()
        modal.update()

        preview_text = modal.txt_preview.get("1.0", "end-1c")
        log_lines.append(" - Aggregation executed. Verifying preview content:")
        assert "app_core.js" in preview_text, "Preview missing app_core.js"
        assert "sub_module.js" in preview_text, "Preview missing sub_module.js"
        assert "esm_module.mjs" not in preview_text, "CRITICAL ERROR: Preview contains esm_module.mjs!"
        assert "helper.mjs" not in preview_text, "CRITICAL ERROR: Preview contains helper.mjs!"
        assert "commonjs.cjs" not in preview_text, "CRITICAL ERROR: Preview contains commonjs.cjs!"
        assert "react_view.jsx" not in preview_text, "CRITICAL ERROR: Preview contains react_view.jsx!"
        log_lines.append(" - Preview content verified: Zero non-.js files present.")

        # Step 4: Verify generated aggregate file on disk
        latest_report = modal.last_generated_report
        assert latest_report and os.path.isfile(latest_report), "Report file not created on disk!"
        with open(latest_report, "r", encoding="utf-8") as rf:
            report_content = rf.read()
        
        assert "esm_module.mjs" not in report_content, "CRITICAL ERROR: Aggregate report contains .mjs!"
        assert "helper.mjs" not in report_content, "CRITICAL ERROR: Aggregate report contains helper.mjs!"
        assert "commonjs.cjs" not in report_content, "CRITICAL ERROR: Aggregate report contains .cjs!"
        assert "react_view.jsx" not in report_content, "CRITICAL ERROR: Aggregate report contains .jsx!"
        log_lines.append(f" - Report file on disk verified clean: {latest_report}")

    finally:
        try:
            modal.destroy()
            app.destroy()
        except Exception:
            pass

        if os.path.exists(sandbox_dir):
            shutil.rmtree(sandbox_dir, ignore_errors=True)
            log_lines.append(" - Cleaned up test sandbox directory.")

    log_lines.append("\n=== All Verification Tests Passed: JS Filter Exclusively Targets .js Files ===")

    res_dir = r"E:\DOCU\results\v0.09"
    os.makedirs(res_dir, exist_ok=True)
    log_file = os.path.join(res_dir, "operational_log.txt")
    with open(log_file, "w", encoding="utf-8") as lf:
        lf.write("\n".join(log_lines))
    print(f"Log written to {log_file}")
    for line in log_lines:
        print(line)

if __name__ == "__main__":
    run_diagnostics()
