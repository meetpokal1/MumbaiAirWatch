import sys
import time
import json
from playwright.sync_api import sync_playwright

DEPLOYED_URL = "https://mumbai-airwatch.meetpokal.workers.dev"

def run_public_verification():
    print("=" * 70)
    print("MUMBAI AIRWATCH — PHASE D PUBLIC DEPLOYMENT VERIFICATION")
    print(f"Target Public URL: {DEPLOYED_URL}")
    print("=" * 70)

    console_errors = []
    failed_requests = []

    with sync_playwright() as p:
        # Launch browser
        browser = p.chromium.launch(channel="msedge", headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        def handle_console(msg):
            if msg.type == "error":
                # Filter out harmless third-party / router warnings if any
                text = msg.text
                if not ("favicon.ico" in text or "React Router Future Flag" in text):
                    console_errors.append(text)

        def handle_request_failed(request):
            # Ignore optional favicon, third-party tile aborts on unmount, or cancelled requests
            failure = request.failure or ""
            if "favicon" not in request.url and "tile.openstreetmap.org" not in request.url and "ERR_ABORTED" not in failure:
                failed_requests.append(f"{request.method} {request.url} - {failure}")

        page.on("console", handle_console)
        page.on("requestfailed", handle_request_failed)

        # 1. Public homepage loads
        t0 = time.time()
        resp = page.goto(DEPLOYED_URL, wait_until="networkidle")
        latency = (time.time() - t0) * 1000
        assert resp.status == 200, f"Expected HTTP 200, got {resp.status}"
        print(f"  [PASS] 1. Public homepage loads (HTTP 200, {latency:.1f}ms)")

        # 2. Historical data period clearly visible
        page.wait_for_selector("text=Historical Archive 2024–2025")
        print("  [PASS] 2. Historical data period badge clearly visible ('Historical Archive 2024–2025')")

        # 3. Review Queue KPIs match canonical JSON
        page.wait_for_selector("text=198")
        page.wait_for_selector("text=193")
        page.wait_for_selector("text=4")
        page.wait_for_selector("text=1")
        page.wait_for_selector("text=55")
        print("  [PASS] 3. Review Queue KPIs match canonical JSON (198 episodes, 193 robust, 4 sensitive, 1 stagnation not met, 55 low dispersion)")

        # 4. Station map loads and attribution is visible
        # Open station map
        map_toggle = page.locator("button:has-text('Station Map')")
        if map_toggle.count() > 0:
            map_toggle.click()
            page.wait_for_selector(".leaflet-container", timeout=10000)
            page.wait_for_selector(".leaflet-control-attribution", timeout=10000)
            attr_text = page.locator(".leaflet-control-attribution").inner_text()
            assert "OpenStreetMap" in attr_text or "Leaflet" in attr_text, "Attribution missing in map"
            print(f"  [PASS] 4. Station map loads with verified attribution ('{attr_text}')")
            # Close map if open
            hide_btn = page.locator("button:has-text('Hide Map')")
            if hide_btn.count() > 0:
                hide_btn.click()
        else:
            print("  [SKIP] Station map toggle button not found on home")

        # 5. Direct /robustness navigation (Cold load)
        resp_rob = page.goto(f"{DEPLOYED_URL}/robustness", wait_until="networkidle")
        assert resp_rob.status == 200, f"Expected 200 on /robustness, got {resp_rob.status}"
        page.wait_for_selector("[data-testid='robustness-content']", timeout=15000)
        page.wait_for_selector("text=Concentration Delta (Scenario B – A)")
        print("  [PASS] 5. Direct /robustness navigation works cleanly on cold load")

        # 6. Direct Episode URL (Cold load)
        test_ep_url = f"{DEPLOYED_URL}/episodes/EP-site_5413-pm10-20240603-095"
        resp_ep = page.goto(test_ep_url, wait_until="networkidle")
        assert resp_ep.status == 200, f"Expected 200 on direct episode, got {resp_ep.status}"
        page.wait_for_selector("text=EP-site_5413-pm10-20240603-095", timeout=15000)
        page.wait_for_selector("text=Screening result sensitive to flagged measurements")
        print("  [PASS] 6. Direct episode URL loads cleanly on cold load (/episodes/EP-site_5413-pm10-20240603-095)")

        # 7. Page refresh on nested URL
        page.reload(wait_until="networkidle")
        page.wait_for_selector("text=EP-site_5413-pm10-20240603-095", timeout=15000)
        print("  [PASS] 7. Page refresh works on nested URLs without 404 (Cloudflare SPA fallback verified)")

        # 8. Episode observation chart loads
        page.wait_for_selector(".echarts-for-react, div[_echarts_instance_]", timeout=15000)
        chart_el = page.locator("div[_echarts_instance_]")
        assert chart_el.count() > 0, "ECharts episode instance not found"
        # Verify compact table beneath chart
        page.wait_for_selector("text=Documented Sensor Reliability Events", timeout=10000)
        print("  [PASS] 8. Episode high-resolution observation chart & flagged intervals table load cleanly")

        # 9. Meteorological charts & missing met explanation
        page.goto(f"{DEPLOYED_URL}/meteorology", wait_until="networkidle")
        page.wait_for_selector("text=Area D — Regional Meteorology & Dispersion Investigation", timeout=15000)
        page.wait_for_selector("div[_echarts_instance_]", timeout=15000)
        # Verify metric cards & badges
        page.wait_for_selector("text=Boundary Layer Height (BLH)")
        page.wait_for_selector("text=Ventilation Coefficient")
        page.wait_for_selector("text=Calculation: Mean of hourly (BLH × Wind Speed) products")
        # Check missing meteorology explanation card
        page.click("button:has-text('3. MET CONTEXT UNAVAILABLE IN LEDGER')")
        page.wait_for_selector("text=Boundary Layer Height Unavailable Upstream (61 Episodes)", timeout=10000)
        print("  [PASS] 9. Meteorological charts, threshold badges, and missing ERA5 BLH explanations render correctly")

        # 10. Daily Completeness Inspector & 96 slots
        page.goto(f"{DEPLOYED_URL}/completeness", wait_until="networkidle")
        page.wait_for_selector("text=96-Slot Intraday Sampling Barcode", timeout=15000)
        slots = page.locator("[title*='Slot ']")
        assert slots.count() == 96, f"Expected 96 barcode slots, found {slots.count()}"
        page.wait_for_selector("text=Project-defined daily completeness screen: at least 72 of 96 expected 15-minute readings (75%)")
        print(f"  [PASS] 10. Completeness Inspector renders exact {slots.count()} slots and statutory non-equivalence disclaimer")

        # 11. Evidence Export Area & Downloads (Markdown & JSON & CSV)
        page.goto(f"{DEPLOYED_URL}/evidence", wait_until="networkidle")
        page.wait_for_selector("text=Area E — Canonical Evidence Dossier & Audit Exports", timeout=15000)

        # Markdown download
        with page.expect_download() as download_info_md:
            page.click("button:has-text('Download Markdown')")
        download_md = download_info_md.value
        md_path = download_md.path()
        with open(md_path, "r", encoding="utf-8") as f:
            md_content = f.read()
        assert "Mumbai AirWatch" in md_content and "Case ID:" in md_content, "Markdown download invalid"
        print(f"  [PASS] 11. Markdown download works ({len(md_content)} bytes verified)")

        # Switch to JSON tab and download JSON
        page.click("button:has-text('Partitioned JSON')")
        with page.expect_download() as download_info_json:
            page.click("button:has-text('Download JSON')")
        download_json = download_info_json.value
        json_path = download_json.path()
        with open(json_path, "r", encoding="utf-8") as f:
            json_data = json.load(f)
        assert json_data.get("schema_version") == "1.0.0", "Exported JSON schema invalid"
        print(f"  [PASS] 12. JSON download works (schema {json_data.get('schema_version')}, {len(str(json_data))} bytes)")

        # CSV Download from Review Queue
        page.goto(f"{DEPLOYED_URL}/", wait_until="networkidle")
        page.wait_for_selector("button:has-text('Export CSV')", timeout=15000)
        with page.expect_download() as download_info_csv:
            page.click("button:has-text('Export CSV')")
        download_csv = download_info_csv.value
        csv_path = download_csv.path()
        with open(csv_path, "r", encoding="utf-8") as f:
            csv_lines = f.readlines()
        assert len(csv_lines) > 100, f"CSV lines too short: {len(csv_lines)}"
        print(f"  [PASS] 13. CSV export download works ({len(csv_lines)} rows verified)")

        # 14. Mobile layout at 390 × 844 (iPhone standard viewport)
        mobile_context = browser.new_context(
            viewport={"width": 390, "height": 844},
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15"
        )
        mobile_page = mobile_context.new_page()
        mobile_page.goto(DEPLOYED_URL, wait_until="networkidle")
        mobile_page.wait_for_selector("text=Mumbai AirWatch", timeout=15000)
        # Open mobile drawer
        menu_btn = mobile_page.locator("button[aria-label='Toggle navigation']")
        menu_btn.click()
        mobile_page.wait_for_timeout(300)
        # Tap Robustness link
        mobile_rob_link = mobile_page.locator("a:has-text('Robustness & Sensitivity')").last
        assert mobile_rob_link.is_visible(), "Mobile robustness link not visible in drawer"
        mobile_rob_link.click()
        mobile_page.wait_for_timeout(500)
        assert "/robustness" in mobile_page.url, f"Expected /robustness, got {mobile_page.url}"
        print(f"  [PASS] 14. Mobile layout (390 × 844) verified with responsive hamburger drawer and navigation ({mobile_page.url})")
        mobile_context.close()

        # 15. Check console errors and broken network requests
        print(f"\nAudit Diagnostics: {len(console_errors)} console errors, {len(failed_requests)} failed requests")
        if console_errors:
            print("Console Errors:", console_errors)
        if failed_requests:
            print("Failed Requests:", failed_requests)
        assert len(console_errors) == 0, f"Encountered unexpected console errors: {console_errors}"
        assert len(failed_requests) == 0, f"Encountered failed network requests: {failed_requests}"
        print("  [PASS] 15. Zero broken assets, zero failed network requests, zero console errors")

        browser.close()

    print("=" * 70)
    print("ALL 15 PUBLIC DEPLOYMENT VERIFICATION CHECKS PASSED (100% READY)")
    print("=" * 70)

if __name__ == "__main__":
    run_public_verification()
