import subprocess
import time
import urllib.request
import json
import sys
import os

PORT = 8787
BASE_URL = f"http://localhost:{PORT}"

def test_url(url, expected_status=200, check_json=False):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=10) as resp:
        status = resp.getcode()
        body = resp.read()
        if status != expected_status:
            raise Exception(f"Expected status {expected_status}, got {status} for {url}")
        if check_json:
            parsed = json.loads(body.decode('utf-8'))
            return status, len(body), parsed
        return status, len(body), body.decode('utf-8', errors='ignore')

def main():
    print(f"[1] Starting wrangler dev on port {PORT}...")
    cwd = os.path.join(os.getcwd(), "frontend")
    proc = subprocess.Popen(
        ["npx", "wrangler", "dev", "--port", str(PORT), "--ip", "127.0.0.1"],
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        shell=True
    )
    
    server_ready = False
    start_time = time.time()
    for _ in range(30):
        try:
            status, length, content = test_url(f"{BASE_URL}/")
            if status == 200 and "<!doctype html>" in content.lower():
                server_ready = True
                print(f"[PASS] Wrangler dev is running and served index.html (status {status})")
                break
        except Exception as e:
            time.sleep(1)
            
    if not server_ready:
        proc.terminate()
        print("ERROR: Wrangler dev failed to start within 30 seconds.")
        sys.exit(1)
        
    try:
        # 1. Homepage loads
        status, length, content = test_url(f"{BASE_URL}/")
        assert status == 200 and 'id="root"' in content, "Root element missing in homepage"
        print("  [PASS] Homepage loads cleanly with SPA root element")

        # 2. /robustness loads directly (SPA fallback)
        status, length, content = test_url(f"{BASE_URL}/robustness")
        assert status == 200 and 'id="root"' in content, "/robustness SPA fallback failed"
        print("  [PASS] /robustness loads directly via SPA fallback")

        # 3. Direct episode URL loads (SPA fallback)
        status, length, content = test_url(f"{BASE_URL}/episodes/EP-site_5413-pm10-20240603-095")
        assert status == 200 and 'id="root"' in content, "Direct episode URL SPA fallback failed"
        print("  [PASS] Direct episode URL loads directly via SPA fallback")

        # 4. /data/manifest.json returns valid JSON
        status, length, manifest = test_url(f"{BASE_URL}/data/manifest.json", check_json=True)
        assert status == 200 and manifest.get("schema_version") == "1.0.0", "Manifest JSON invalid"
        print(f"  [PASS] /data/manifest.json returns valid JSON (version {manifest.get('schema_version')}, {len(manifest.get('episodes', []))} episodes)")

        # 5. Episode JSON file returns valid JSON
        status, length, ep_data = test_url(f"{BASE_URL}/data/episodes/EP-site_5413-pm10-20240603-095.json", check_json=True)
        assert status == 200 and ep_data.get("episode_id") == "EP-site_5413-pm10-20240603-095", "Episode JSON invalid"
        print(f"  [PASS] Episode JSON returns valid JSON for {ep_data.get('episode_id')}")

        # 6. CSS and JS load without errors
        # Find asset links in homepage content (internal assets starting with /assets/)
        import re
        css_match = re.search(r'href="(/assets/[^"]+\.css)"', content)
        js_match = re.search(r'src="(/assets/[^"]+\.js)"', content)
        
        assert css_match, "No CSS asset found in index.html"
        assert js_match, "No JS asset found in index.html"
        
        css_url = f"{BASE_URL}{css_match.group(1)}"
        js_url = f"{BASE_URL}{js_match.group(1)}"
        
        status, css_len, _ = test_url(css_url)
        assert status == 200 and css_len > 1000, f"Failed loading CSS asset from {css_url}"
        print(f"  [PASS] CSS asset loads cleanly ({css_len} bytes) from {css_url}")

        status, js_len, _ = test_url(js_url)
        assert status == 200 and js_len > 1000, f"Failed loading JS asset from {js_url}"
        print(f"  [PASS] JS asset loads cleanly ({js_len} bytes) from {js_url}")

        print("\nALL WRANGLER DEV LOCAL TESTS PASSED SUCCESSFULLY!")

    finally:
        print("[*] Shutting down wrangler dev...")
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

if __name__ == "__main__":
    main()
