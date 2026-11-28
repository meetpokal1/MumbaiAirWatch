#!/usr/bin/env python3
"""Mumbai AirWatch — Production Screenshot Capture Automation.

Uses Playwright to launch a headless browser against the production Vite preview server
and captures real rendered screenshots across desktop and mobile viewports with
explicit application readiness conditions.
"""

import os
import subprocess
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    root = Path(__file__).resolve().parent.parent
    frontend_dir = root / "frontend"
    out_dir = root / "reports" / "phaseB2" / "screenshots"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("[1] Launching Vite preview server on port 4173...")
    cmd = ["npm.cmd" if os.name == "nt" else "npm", "run", "preview", "--", "--port", "4173"]
    proc = subprocess.Popen(
        cmd,
        cwd=str(frontend_dir),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    time.sleep(3) # Wait for preview server to start

    try:
        print("[2] Launching Playwright browser (Edge channel)...")
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)

            # 1. Review Queue Desktop (1440x900)
            print("[3/10] Capturing Review Queue Desktop...")
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto("http://localhost:4173/", wait_until="networkidle")
            page.wait_for_selector("table tbody tr", timeout=8000)
            page.wait_for_selector("text=198", timeout=8000)
            page.screenshot(path=str(out_dir / "01_review_queue_desktop.png"), full_page=False)

            # 2. Review Queue Mobile (390x844 - iPhone 14)
            print("[4/10] Capturing Review Queue Mobile...")
            page_mobile = browser.new_page(viewport={"width": 390, "height": 844})
            page_mobile.goto("http://localhost:4173/", wait_until="networkidle")
            page_mobile.wait_for_selector("text=198", timeout=8000)
            page_mobile.screenshot(path=str(out_dir / "02_review_queue_mobile.png"), full_page=False)
            page_mobile.close()

            # 3. Episode Evidence Dossier (Area B Desktop)
            print("[5/10] Capturing Episode Evidence Dossier Desktop...")
            page.goto("http://localhost:4173/episodes/EP-site_5413-pm10-20240603-095", wait_until="networkidle")
            page.wait_for_selector("text=EP-site_5413-pm10-20240603-095", timeout=8000)
            page.wait_for_selector("canvas", timeout=8000)
            page.wait_for_selector("text=Documented Sensor Reliability Events", timeout=8000)
            page.wait_for_timeout(500)
            page.screenshot(path=str(out_dir / "03_episode_evidence_dossier.png"), full_page=False)

            # 3b. Episode Evidence Dossier Mobile
            print("[5b/10] Capturing Episode Evidence Dossier Mobile...")
            page_mobile = browser.new_page(viewport={"width": 390, "height": 844})
            page_mobile.goto("http://localhost:4173/episodes/EP-site_5413-pm10-20240603-095", wait_until="networkidle")
            page_mobile.wait_for_selector("text=EP-site_5413-pm10-20240603-095", timeout=8000)
            page_mobile.wait_for_selector("canvas", timeout=8000)
            page_mobile.wait_for_timeout(500)
            page_mobile.screenshot(path=str(out_dir / "03_episode_evidence_dossier_mobile.png"), full_page=False)
            page_mobile.close()

            # 4. Robustness & Sensitivity (Area C Desktop)
            print("[6/10] Capturing Robustness & Sensitivity Desktop...")
            page.goto("http://localhost:4173/robustness", wait_until="networkidle")
            page.wait_for_selector('[data-testid="robustness-content"]', timeout=8000)
            page.wait_for_selector("text=Scenario A", timeout=8000)
            page.wait_for_selector("text=Scenario B", timeout=8000)
            page.wait_for_selector("text=-25.57 µg/m³", timeout=8000)
            page.wait_for_timeout(500)
            page.screenshot(path=str(out_dir / "04_robustness_sensitivity.png"), full_page=False)

            # 4b. Robustness & Sensitivity Mobile
            print("[6b/10] Capturing Robustness & Sensitivity Mobile...")
            page_mobile = browser.new_page(viewport={"width": 390, "height": 844})
            page_mobile.goto("http://localhost:4173/robustness", wait_until="networkidle")
            page_mobile.wait_for_selector('[data-testid="robustness-content"]', timeout=8000)
            page_mobile.wait_for_selector("text=Scenario A", timeout=8000)
            page_mobile.wait_for_timeout(500)
            page_mobile.screenshot(path=str(out_dir / "04_robustness_sensitivity_mobile.png"), full_page=False)
            page_mobile.close()

            # 5. Regional Meteorology (Area D Desktop)
            print("[7/10] Capturing Regional Meteorology Context Desktop...")
            page.goto("http://localhost:4173/meteorology", wait_until="networkidle")
            page.wait_for_selector("text=Boundary Layer Height (BLH)", timeout=8000)
            page.wait_for_selector("canvas", timeout=8000)
            page.wait_for_selector("text=Mean of hourly (BLH × Wind Speed) products", timeout=8000)
            page.wait_for_timeout(500)
            page.screenshot(path=str(out_dir / "05_regional_meteorology.png"), full_page=False)

            # 5b. Regional Meteorology Mobile
            print("[7b/10] Capturing Regional Meteorology Context Mobile...")
            page_mobile = browser.new_page(viewport={"width": 390, "height": 844})
            page_mobile.goto("http://localhost:4173/meteorology", wait_until="networkidle")
            page_mobile.wait_for_selector("text=Boundary Layer Height (BLH)", timeout=8000)
            page_mobile.wait_for_timeout(500)
            page_mobile.screenshot(path=str(out_dir / "05_regional_meteorology_mobile.png"), full_page=False)
            page_mobile.close()

            # 6. Evidence Export (Area E Desktop)
            print("[8/10] Capturing Evidence Export Desktop...")
            page.goto("http://localhost:4173/evidence", wait_until="networkidle")
            page.wait_for_selector("text=Area E — Canonical Evidence Dossier", timeout=8000)
            page.wait_for_selector("pre", timeout=8000)
            page.wait_for_timeout(500)
            page.screenshot(path=str(out_dir / "06_evidence_export.png"), full_page=False)

            # 7. Daily Completeness Inspector (Area F Desktop)
            print("[9/10] Capturing Daily Completeness Inspector Desktop...")
            page.goto("http://localhost:4173/completeness", wait_until="networkidle")
            page.wait_for_selector("text=Area F — Daily Completeness & Screening Inspector", timeout=8000)
            page.wait_for_selector("[title*='Slot ']", timeout=8000)
            page.wait_for_timeout(500)
            page.screenshot(path=str(out_dir / "07_daily_completeness_inspector.png"), full_page=False)

            browser.close()
            print("Successfully captured all desktop and mobile screenshots into reports/phaseB2/screenshots/!")

    finally:
        print("Shutting down preview server...")
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()

if __name__ == "__main__":
    main()
