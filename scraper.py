#!/usr/bin/env python3
"""
Martindale.com Law Firm Scraper
===============================
Extracts Personal Injury solo-practitioner law firm records from Martindale.com
search results and exports them to CSV.

Uses undetected-chromedriver to bypass bot detection (fixes 403 errors).

Usage:
    1. Configure the settings below (START_PAGE, END_PAGE, MAX_FIRMS, HEADLESS)
    2. Run:  python scraper.py
    3. Output: martindale_firms4.csv
"""

import csv
import random
import time
import os
import ssl
from datetime import datetime

# --- SSL Certificate Fix (macOS Python 3.12+ removes bundled certs) ---
# Must run BEFORE importing undetected_chromedriver, which makes HTTPS calls on import.
import certifi
os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()
ssl._create_default_https_context = ssl.create_default_context
# Rebuild the default context with certifi's CA bundle
_ctx = ssl.create_default_context(cafile=certifi.where())
ssl._create_default_https_context = lambda: _ctx

from bs4 import BeautifulSoup
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ============================================================================
# CONFIGURATION — Adjust these before running
# ============================================================================

START_PAGE = 39        # First page to scrape
END_PAGE = 59          # Last page to scrape (inclusive). ~30 firms/page, so 169 pages ≈ 5,000+ firms
MAX_FIRMS = 500         # Stop once this many unique firms are collected
HEADLESS = False        # Set True for headless mode; False to see the browser & handle CAPTCHAs
OUTPUT_FILE = "martindale_firms4.csv"

# Delay range (seconds) between page loads — mimics human pacing
MIN_DELAY = 3
MAX_DELAY = 7

# ============================================================================
# URL TEMPLATE — Only the page number changes; the params blob is untouched
# ============================================================================

PARAMS_BLOB = (
    "eyJ0eXBlIjoibGF3ZmlybSIsInRlcm0iOiJQZXJzb25hbCBpbmp1cnkiLCJwYWdlVGl0bGUi"
    "OiJhOlBlcnNvbmFsIEluanVyeSIsImluaXRpYWxVcmwiOnsicHJhY3RpY2VBcmVhcyI6WyJQ"
    "ZXJzb25hbCBJbmp1cnkiXSwic2VhcmNoU2VlZCI6IjE5NzI4ODQyOTgiLCJtYWluT2ZmaWNl"
    "RmxhZyI6IlkiLCJrZXl3b3JkIjoiIiwicGFnZVRpdGxlIjoiYTpQZXJzb25hbCBJbmp1cnki"
    "fSwicHJhY3RpY2VBcmVhcyI6WyJQZXJzb25hbCBJbmp1cnkiXSwicHJhY3RpY2VBcmVhc1Jl"
    "Y2VudHMiOlsiUGVyc29uYWwgSW5qdXJ5Il0sImZpcm1TaXplIjpbIjF0bzEiXSwiZmlybVNp"
    "emVSZWNlbnRzIjpbIjF0bzEiXSwicGFnZSI6MSwibGltaXQiOjMwLCJvZmZzZXQiOjAsInNv"
    "cnQiOiIiLCJzb3J0VHlwZSI6IiIsImNsZWFyUGFyYW1zIjpmYWxzZSwia2V5d29yZCI6IiIs"
    "ImNsZWFyQWxsRmlsdGVycyI6ImV5SndWSGx3WlVaaFkyVjBJanA3SW1acGNtMGlPakFzSW5S"
    "dmRHRnNJam93ZlN3aWNISmhZM1JwWTJWQmNtVmhjMFpoWTJWMElqcDdJbEJsY25OdmJtRnNJ"
    "RWx1YW5WeWVTSTZNQ3dpVEdsMGFXZGhkR2x2YmlJNk1Dd2lRM0pwYldsdVlXd2dUR0YzSWpv"
    "d0xDSkdZVzFwYkhrZ1RHRjNJam93TENLU1pXRnNJRVZ6ZEdGMFpTSTZNQ3dpVjJsc2JITWdZ"
    "VzVrSUZCeWIySmhkR1VpT2pBc0lrRjFkRzl0YjJKcGJHVWdRV05qYVdSbGJuUnpJam93TENG"
    "Q2RYTnBibVZ6Y3lCTVlYY2lPakFzSWxSeWRYTjBjeUJoYm1RZ1JYTjBZWFJsY3lJNk1Dd2lS"
    "Mlc1WlhKaGJDQlFjbUZqZEdsalpTSTZNQ3dpUTJsMmFXd2dUR2wwYVdkaGRHbHZiaUk2TUN3"
    "aVNXNXpkWEpoYm1ObElqb3dMQ0pYY205dVoyWjFiQ0JFWldGMGFDSTZNQ3dpUTI5dGJXVnlZ"
    "MmxoYkNCTVlYY2lPakFzSWtWemRHRjBaU0JRYkdGdWJtbHVaeUk2TUN3aVJHbDJiM0pqWlNJ"
    "Nk1Dd2lkRzkwWVd3aU9qQjlMQ0puWlc5TWIyTmhkR2x2YmtaaFkyVjBJanA3SWtodmRYTjBi"
    "MjRzSUZSWUlqb3dMQ0pPWlhjZ1dXOXlheXdnVGxraU9qQXNJa05vYVdOaFoyOHNJRWxNSWpv"
    "d0xDSk1iM01nUVc1blpXeGxjeXdnUTBFaU9qQXNJa1JoYkd4aGN5d2dWRmdpT2pBc0lrRjBi"
    "R0Z1ZEdFc0lFZEJJam93TENKVFlXNGdSR2xsWjI4c0lFTkJJam93TENKVFlXNGdRVzUwYjI1"
    "cGJ5d2dWRmdpT2pBc0lrMXBZVzFwTENCR1RDSTZNQ3dpVUdocGJHRmtaV3h3YUdsaExDQlFR"
    "U0k2TUN3aVRHRnpJRlpsWjJGekxDQk9WaUk2TUN3aVVHaHZaVzVwZUN3Z1FWb2lPakFzSWxO"
    "bFlYUjBiR1VzSUZkQklqb3dMQ0pCYkdKMWNYVmxjbkYxWlN3Z1RrMGlPakFzSWxSaGJYQmhN"
    "Q0JHVENJNk1Dd2lRMnhsZG1Wc1lXNWtMQ0JQU0NJNk1Dd2lkRzkwWVd3aU9qQjlMQ0poY25S"
    "cFkyeGxSMlZ2VEc5allYUnBiMjVHWVdObGRDSTZleUowYjNSaGJDSTZNSDE5In0%3D"
)

BASE_URL = (
    "https://www.martindale.com/search/attorneys/"
    "?page={page}&params=" + PARAMS_BLOB + "&term=Personal%20injury"
)

# ============================================================================
# USER-AGENT ROTATION
# ============================================================================

USER_AGENTS = [
    # Chrome on macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    # Chrome on Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    # Safari on macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    # Chrome on macOS (older)
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    # Edge on Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
]


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_driver() -> uc.Chrome:
    """Create an undetected Chrome driver that bypasses bot detection."""
    opts = uc.ChromeOptions()
    if HEADLESS:
        opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1440,900")
    opts.add_argument("--no-first-run")
    opts.add_argument("--no-service-autorun")
    opts.add_argument("--password-store=basic")

    driver = uc.Chrome(options=opts, version_main=145)
    return driver


def human_scroll(driver, pause_min=0.3, pause_max=0.8):
    """Simulate human-like incremental scrolling down the page."""
    total_height = driver.execute_script("return document.body.scrollHeight")
    position = 0

    while position < total_height:
        scroll_amount = random.randint(200, 500)
        position += scroll_amount
        driver.execute_script(f"window.scrollTo(0, {position});")
        time.sleep(random.uniform(pause_min, pause_max))

    # Scroll back to top briefly — more human-like
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(random.uniform(0.3, 0.6))


def extract_firms(html: str) -> list[dict]:
    """
    Parse the page HTML and extract firm records.
    Returns a list of dicts with keys: Firm_Name, Website_URL, Primary_Attorney
    """
    soup = BeautifulSoup(html, "html.parser")
    firms = []

    cards = soup.select(".card")
    for card in cards:
        # --- Firm Name ---
        h3 = card.find("h3")
        if not h3:
            continue
        firm_name = h3.get_text(strip=True)
        if not firm_name:
            continue

        # --- Website URL ---
        website_link = card.select_one("a.webstats-website-click")
        website_url = website_link["href"] if website_link and website_link.has_attr("href") else ""

        # --- Primary Attorney ---
        attorney_link = card.select_one('a[href*="/attorney/"]')
        attorney_name = ""
        if attorney_link:
            title = attorney_link.get("title", "")
            if title and " - " in title:
                attorney_name = title.split(" - ")[0].strip()
            elif title:
                attorney_name = title.strip()
            else:
                attorney_name = attorney_link.get_text(strip=True)

        firms.append({
            "Firm_Name": firm_name,
            "Website_URL": website_url,
            "Primary_Attorney": attorney_name,
        })

    return firms


# ============================================================================
# MAIN SCRAPER
# ============================================================================

def main():
    print("=" * 60)
    print("  Martindale.com Law Firm Scraper")
    print(f"  Pages {START_PAGE}–{END_PAGE} | Target: {MAX_FIRMS} firms")
    print(f"  Headless: {HEADLESS}")
    print("=" * 60)

    all_firms: list[dict] = []
    seen_names: set[str] = set()

    print("\n🚀 Launching undetected Chrome browser…")
    driver = create_driver()

    try:
        # --- Warm-up: visit homepage first to establish cookies/session ---
        print("🌐 Warming up — visiting martindale.com homepage…")
        driver.get("https://www.martindale.com/")
        time.sleep(random.uniform(3, 5))

        # Accept cookies if a banner appears
        try:
            cookie_btn = driver.find_element(By.CSS_SELECTOR, "[id*='cookie'] button, [class*='cookie'] button, [id*='consent'] button")
            cookie_btn.click()
            print("   � Accepted cookie consent.")
            time.sleep(1)
        except Exception:
            pass  # No cookie banner — that's fine

        human_scroll(driver)
        time.sleep(random.uniform(1, 2))

        # --- Main scraping loop ---
        for page_num in range(START_PAGE, END_PAGE + 1):
            if len(all_firms) >= MAX_FIRMS:
                print(f"\n✅ Reached {MAX_FIRMS} firms — stopping early.")
                break

            url = BASE_URL.format(page=page_num)
            print(f"\n📄 Page {page_num}: loading…")
            driver.get(url)

            # Wait for cards to render (JS-heavy page)
            try:
                WebDriverWait(driver, 20).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, ".card h3"))
                )
                print(f"   ✔ Page {page_num} loaded successfully.")
            except Exception:
                print(f"   ⚠️  Timed out waiting for cards on page {page_num}.")
                print(f"   Check the browser window for a CAPTCHA or 403 error.")
                input("   Press ENTER after resolving the issue to continue…")
                # Retry wait after manual intervention
                try:
                    WebDriverWait(driver, 20).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".card h3"))
                    )
                except Exception:
                    print(f"   ❌ Still no results on page {page_num}. Skipping.")
                    continue

            # Simulate human scrolling
            human_scroll(driver)
            time.sleep(random.uniform(0.5, 1.0))

            # Extract data
            html = driver.page_source
            page_firms = extract_firms(html)
            print(f"   Found {len(page_firms)} firm cards on page {page_num}")

            # Deduplicate and accumulate
            new_count = 0
            for firm in page_firms:
                name = firm["Firm_Name"]
                if name not in seen_names:
                    seen_names.add(name)
                    all_firms.append(firm)
                    new_count += 1
                    if len(all_firms) >= MAX_FIRMS:
                        break

            print(f"   Added {new_count} new firms (total: {len(all_firms)}/{MAX_FIRMS})")

            # Random delay before next page
            if page_num < END_PAGE and len(all_firms) < MAX_FIRMS:
                delay = random.uniform(MIN_DELAY, MAX_DELAY)
                print(f"   ⏳ Waiting {delay:.1f}s before next page…")
                time.sleep(delay)

    finally:
        driver.quit()

    # ---- Write CSV ----
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), OUTPUT_FILE)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Firm_Name", "Website_URL", "Primary_Attorney"])
        writer.writeheader()
        writer.writerows(all_firms)

    print(f"\n{'=' * 60}")
    print(f"  ✅ Done! {len(all_firms)} firms saved to {output_path}")
    print(f"  📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
