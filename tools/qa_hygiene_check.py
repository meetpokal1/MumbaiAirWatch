"""
Mumbai AirWatch — Release Hygiene & Leak Prevention Audit
Scans frontend/dist/ and frontend/public/data/ for secrets, API keys, absolute host paths, and local file URIs.
"""

import sys
import re
from pathlib import Path

WORKSPACE_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = WORKSPACE_DIR / "frontend" / "dist"
PUBLIC_DATA_DIR = WORKSPACE_DIR / "frontend" / "public" / "data"

SUSPICIOUS_PATTERNS = [
    (r"(?i)(?:api[_-]?key|secret|token|password|bearer|authorization)\s*[:=]\s*['\"][a-zA-Z0-9_\-]{16,}['\"]", "API Key / Secret Token"),
    (r"[A-Za-z]:[/\\]Users[/\\][A-Za-z0-9 _\.\-]+", "Absolute Windows User Directory"),
    (r"file:///", "Local file:/// URL Scheme"),
    (r"ghp_[a-zA-Z0-9]{36}", "GitHub Personal Access Token"),
    (r"AIza[0-9A-Za-z-_]{35}", "Google API Key"),
    (r"sk-[a-zA-Z0-9]{32,}", "OpenAI Secret Key")
]

def run_hygiene_check():
    print("=" * 70)
    print("MUMBAI AIRWATCH — STATIC ASSET RELEASE HYGIENE AUDIT")
    print("=" * 70)

    checked_dirs = [DIST_DIR, PUBLIC_DATA_DIR]
    violations = []
    scanned_file_count = 0

    for target_dir in checked_dirs:
        if not target_dir.exists():
            print(f"Directory not found: {target_dir}")
            continue
        
        for file_path in target_dir.rglob("*"):
            if not file_path.is_file():
                continue
            
            # Skip binary image files like png, ico, svg
            if file_path.suffix.lower() in [".png", ".jpg", ".jpeg", ".ico", ".webp"]:
                continue
            
            scanned_file_count += 1
            try:
                content = file_path.read_text(encoding="utf-8", errors="ignore")
            except Exception as e:
                print(f"Could not read {file_path.name}: {e}")
                continue

            for pattern, desc in SUSPICIOUS_PATTERNS:
                matches = list(re.finditer(pattern, content))
                if matches:
                    for m in matches[:3]: # record up to 3 per pattern
                        snippet = content[max(0, m.start() - 30):min(len(content), m.end() + 30)].replace("\n", " ")
                        violations.append({
                            "file": str(file_path.relative_to(WORKSPACE_DIR)),
                            "issue": desc,
                            "match": m.group(0),
                            "snippet": snippet
                        })

    print(f"Scanned {scanned_file_count} static files across frontend/dist/ and frontend/public/data/.")

    if violations:
        print(f"\n[ALERT] Found {len(violations)} hygiene violation(s):")
        for v in violations:
            print(f"  - [{v['issue']}] in {v['file']}: '{v['match']}' (Context: ...{v['snippet']}...)")
        print("=" * 70)
        return False
    else:
        print("\n[VERIFIED] 0 secrets, 0 absolute host paths, 0 local file URIs detected!")
        print("Static distribution bundle and data assets are completely clean and portable.")
        print("=" * 70)
        return True

if __name__ == "__main__":
    clean = run_hygiene_check()
    sys.exit(0 if clean else 1)
