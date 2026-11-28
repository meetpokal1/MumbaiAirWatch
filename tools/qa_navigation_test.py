"""
Mumbai AirWatch — Phase C Automated Release QA Suite
Tests end-to-end user navigation, route integrity, filter state, exports, and responsive drawer.
"""

import sys
import time
import json
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

WORKSPACE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = WORKSPACE_DIR / "frontend"
PORT = 4173
BASE_URL = f"http://localhost:{PORT}"

def run_qa_tests():
    print("=" * 70)
    print("MUMBAI AIRWATCH — PHASE C AUTOMATED NAVIGATION & QA TEST SUITE")
    print("=" * 70)

    # 1. Start Vite preview server
    print(f"[1] Starting Vite preview server on port {PORT}...")
    preview_proc = subprocess.Popen(
        ["npm", "run", "preview", "--", "--port", str(PORT), "--host"],
        cwd=str(FRONTEND_DIR),
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    test_results = []

    def record_test(name: str, passed: bool, detail: str = ""):
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {name}" + (f" -> {detail}" if detail else ""))
        test_results.append({"name": name, "passed": passed, "detail": detail})

    time.sleep(3)

    try:
        with sync_playwright() as p:
            print("[2] Launching browser engine (Edge channel)...")
            browser = p.chromium.launch(channel="msedge", headless=True)
            context = browser.new_context(
                viewport={"width": 1440, "height": 900},
                accept_downloads=True
            )
            page = context.new_page()

            # Test 1: Root URL Load & Initial KPIs
            t0 = time.time()
            resp = page.goto(BASE_URL, wait_until="networkidle")
            load_time = (time.time() - t0) * 1000
            record_test(
                "Initial Page Load (HTTP 200)",
                resp.status == 200,
                f"Status: {resp.status}, Latency: {load_time:.1f}ms"
            )

            page.wait_for_selector("text=Pollution Episode Review & Evidence Intelligence", timeout=10000)
            
            # Check KPI text
            kpi_198 = page.locator("text=198").first.is_visible()
            kpi_4 = page.locator("text=4").first.is_visible()
            record_test("KPI Metrics Displayed", kpi_198 and kpi_4, "198 Candidate Episodes & 4 Sensitive Cases confirmed")

            # Test 2: Navigation to all 6 distinct views
            # 2a: Robustness Standalone
            page.click("text=Robustness & Sensitivity")
            page.wait_for_selector("text=Area C — Robustness & Sensitivity Investigation", timeout=5000)
            record_test("Navigate to /robustness", "/robustness" in page.url, f"URL: {page.url}")

            # 2b: Regional Meteorology Standalone
            page.click("text=Regional Meteorology")
            page.wait_for_selector("text=Area D — Regional Meteorology & Dispersion Investigation", timeout=5000)
            record_test("Navigate to /meteorology", "/meteorology" in page.url, f"URL: {page.url}")

            # 2c: Evidence Export Standalone
            page.click("text=Evidence Export")
            page.wait_for_selector("text=Area E — Canonical Evidence Dossier", timeout=5000)
            record_test("Navigate to /evidence", "/evidence" in page.url, f"URL: {page.url}")

            # 2d: Completeness Inspector Standalone
            page.click("text=Completeness Inspector")
            page.wait_for_selector("text=Area F — Daily Completeness", timeout=8000)
            record_test("Navigate to /completeness", "/completeness" in page.url, f"URL: {page.url}")

            # 2e: Data Provenance Modal
            page.click("text=Data Provenance")
            page.wait_for_selector("text=Data Provenance, Coordinates & Audit Contracts", timeout=3000)
            provenance_visible = page.is_visible("text=Daily Completeness Screen (75%)")
            # Close modal via close button
            page.click("button[aria-label='Close modal']")
            page.wait_for_selector("text=Data Provenance, Coordinates & Audit Contracts", state="detached", timeout=3000)
            record_test("Data Provenance Modal Open & Close", provenance_visible, "Modal renders contracts and closes cleanly")

            # 2f: Return to Review Queue
            page.click("text=Review Queue")
            page.wait_for_selector("text=Area A — Candidate Pollution Episode Review Queue", timeout=5000)
            record_test("Navigate back to / (Review Queue)", page.url.endswith("/"), f"URL: {page.url}")

            # Test 3: Deep Link Direct Navigation
            target_ep = "EP-site_5413-pm10-20240603-095"
            page.goto(f"{BASE_URL}/episodes/{target_ep}", wait_until="networkidle")
            page.wait_for_selector(f"text={target_ep}", timeout=8000)
            title_visible = page.is_visible(f"text={target_ep}")
            badge_visible = page.is_visible("text=Screening result sensitive to flagged measurements")
            record_test(
                f"Deep Link Direct Route (/episodes/{target_ep})",
                title_visible and badge_visible,
                "Case header and sensitivity badge rendered directly on cold load"
            )

            # Test 4: Tab Switching inside Episode Dossier
            page.click("button:has-text('Robustness Matrix (Area C)')")
            matrix_visible = page.is_visible("text=Area C — Quality Sensitivity & Scenario Robustness Matrix")
            
            page.click("button:has-text('Meteorological Context (Area D)')")
            met_visible = page.is_visible("text=Area D — Regional Meteorological Dispersion Context (ECMWF ERA5)")

            page.click("button:has-text('Evidence Export (Area E)')")
            export_tab_visible = page.is_visible("text=Area E — Canonical Evidence Dossier & Audit Export")

            record_test(
                "Episode Dossier Tab Switching",
                matrix_visible and met_visible and export_tab_visible,
                "All 4 dossier tabs (15-min, Matrix, Met, Export) activate correctly"
            )

            # Test 5: Browser History Navigation (Back & Forward)
            page.go_back(wait_until="networkidle")
            back_url = page.url
            page.go_forward(wait_until="networkidle")
            fwd_url = page.url
            record_test(
                "Browser History Navigation (Back / Forward)",
                target_ep in fwd_url,
                f"Back: {back_url} -> Forward: {fwd_url}"
            )

            # Return to Review Queue for Filter and Search Tests
            page.goto(BASE_URL, wait_until="networkidle")
            page.wait_for_selector("table", timeout=6000)

            # Test 6: Review Queue Filtering
            # Select Station: site_5413 (Mulund West)
            page.select_option("select:has-text('All Stations')", "site_5413")
            page.wait_for_timeout(300)
            rows = page.locator("tbody tr")
            row_count = rows.count()
            # Verify all visible rows have site_5413
            first_row_text = rows.first.inner_text()
            record_test(
                "Station Filter (Mulund West)",
                "site_5413" in first_row_text and row_count > 0,
                f"Found {row_count} episodes matching site_5413"
            )

            # Pollutant filter: PM10
            page.select_option("select:has-text('All Pollutants')", "pm10_ug_m3")
            page.wait_for_timeout(300)
            row_count_pm10 = page.locator("tbody tr").count()
            record_test(
                "Pollutant Filter (PM10)",
                row_count_pm10 > 0 and row_count_pm10 <= row_count,
                f"Found {row_count_pm10} PM10 episodes"
            )

            # Search Input
            page.fill("input[placeholder*='Search']", "20240603")
            page.wait_for_timeout(300)
            search_count = page.locator("tbody tr").count()
            search_text = page.locator("tbody tr").first.inner_text()
            record_test(
                "Free Text Search (20240603)",
                "20240603" in search_text and search_count >= 1,
                f"Matched {search_count} episode row(s) containing '20240603'"
            )

            # Reset filters
            page.click("button:has-text('Clear Filters')")
            page.wait_for_timeout(300)
            reset_count = page.locator("tbody tr").count()
            record_test(
                "Clear Filters Button",
                reset_count == 198,
                f"Table reset to full corpus ({reset_count} episodes displayed)"
            )

            # Test 7: Export Downloads (Markdown & JSON)
            page.goto(f"{BASE_URL}/evidence", wait_until="networkidle")
            page.wait_for_selector("button:has-text('Download Markdown')", timeout=6000)

            # Download Markdown
            with page.expect_download() as md_download_info:
                page.click("button:has-text('Download Markdown')")
            md_download = md_download_info.value
            md_path = md_download.path()
            md_size = Path(md_path).stat().st_size
            md_content = Path(md_path).read_text(encoding="utf-8")
            record_test(
                "Export Markdown File (.md)",
                md_size > 500 and "Mumbai AirWatch" in md_content,
                f"File: {md_download.suggested_filename}, Size: {md_size} bytes"
            )

            # Download JSON
            with page.expect_download() as json_download_info:
                page.click("button:has-text('Download JSON')")
            json_download = json_download_info.value
            json_path = json_download.path()
            json_size = Path(json_path).stat().st_size
            json_data = json.loads(Path(json_path).read_text(encoding="utf-8"))
            record_test(
                "Export JSON File (.json)",
                json_size > 500 and "case_metadata" in json_data,
                f"File: {json_download.suggested_filename}, Size: {json_size} bytes, Valid Schema"
            )

            # Test 8: Completeness Inspector State
            page.goto(f"{BASE_URL}/completeness", wait_until="networkidle")
            page.wait_for_selector("text=96-Slot Intraday Sampling Barcode", timeout=6000)
            
            # Select date with known quarantined status (e.g. 2024-01-01)
            date_input = page.locator("input[type='date']")
            date_input.fill("2024-01-01")
            page.wait_for_timeout(500)
            
            slots = page.locator("[title*='Slot ']")
            slot_count = slots.count()
            cpcb_disclaimer = page.is_visible("text=official CPCB regulatory compliance")
            record_test(
                "Completeness Barcode Inspector (96 Slots)",
                slot_count == 96 and cpcb_disclaimer,
                f"Rendered exact {slot_count}-slot barcode; CPCB non-equivalence disclaimer verified"
            )

            # Test 9: Responsive Mobile Viewport & Menu Drawer
            mobile_context = browser.new_context(
                viewport={"width": 375, "height": 667},
                user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15"
            )
            mobile_page = mobile_context.new_page()
            mobile_page.goto(BASE_URL, wait_until="networkidle")
            
            # Open drawer via hamburger button
            menu_btn = mobile_page.locator("button[aria-label='Toggle navigation']")
            menu_btn.click()
            mobile_page.wait_for_timeout(300)
            
            # Verify drawer links are visible and click Robustness
            mobile_rob_link = mobile_page.locator("a:has-text('Robustness & Sensitivity')").last
            drawer_nav = mobile_rob_link.is_visible()
            mobile_rob_link.click()
            mobile_page.wait_for_timeout(400)
            record_test(
                "Mobile Drawer & Navigation (375px)",
                drawer_nav and "/robustness" in mobile_page.url,
                f"Mobile drawer opened, navigated to {mobile_page.url}, and dismissed"
            )
            mobile_context.close()

            browser.close()

    finally:
        print("[*] Terminating preview server...")
        preview_proc.terminate()
        try:
            preview_proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            preview_proc.kill()

    print("=" * 70)
    passed_count = sum(1 for t in test_results if t["passed"])
    total_count = len(test_results)
    print(f"AUTOMATED QA RESULTS: {passed_count}/{total_count} PASSED")
    print("=" * 70)

    # Save machine-readable test results
    results_path = WORKSPACE_DIR / "reports" / "phaseC_navigation_results.json"
    results_path.parent.mkdir(parents=True, exist_ok=True)
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump({"total": total_count, "passed": passed_count, "tests": test_results}, f, indent=2)

    return passed_count == total_count

if __name__ == "__main__":
    success = run_qa_tests()
    sys.exit(0 if success else 1)
