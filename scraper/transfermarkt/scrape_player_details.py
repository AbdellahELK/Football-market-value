from playwright.sync_api import sync_playwright
import pandas as pd
import re
import time
import random

INPUT_CSV = "scraper/output/premier_league_players.csv"
OUTPUT_CSV = "scraper/output/premier_league_players_details.csv"


def safe_text(locator):
    try:
        if locator.count() > 0:
            return locator.first.inner_text().strip()
    except:
        pass
    return None


def extract_field(page, label):
    """
    Try to find a field by its label.
    """
    try:
        locator = page.locator(f"text='{label}'").first

        if locator.count() == 0:
            return None

        parent = locator.locator("xpath=..")
        text = parent.inner_text()

        text = text.replace(label, "").strip()

        if text:
            return text
    except:
        pass

    return None


def extract_market_value(page):
    selectors = [
        ".data-header__market-value-wrapper",
        ".tm-player-market-value-development__current-value",
        ".data-header__box--small",
    ]

    for selector in selectors:
        try:
            value = safe_text(page.locator(selector))
            if value and "€" in value:
                return value
        except:
            pass

    return None


def extract_name(page):
    selectors = [
        "h1",
        ".data-header__headline-wrapper",
        ".data-header__headline-container h1",
    ]

    for selector in selectors:
        name = safe_text(page.locator(selector))
        if name:
            return name

    return None


def extract_position(page):
    selectors = [
        ".detail-position__position",
        ".data-header__position",
    ]

    for selector in selectors:
        pos = safe_text(page.locator(selector))
        if pos:
            return pos

    pos = extract_field(page, "Position")
    return pos


def scrape_player(page, row):

    url = row["url"]

    club = row["club"]

    print(f"Scraping {url}")

    page.goto(url, wait_until="domcontentloaded")

    page.wait_for_timeout(1500)

    body = page.locator("body").inner_text()

    player = {
        "name": extract_name(page),
        "club": club,
        "url": url,
        "age": None,
        "date_of_birth": None,
        "nationality": None,
        "height": None,
        "position": extract_position(page),
        "preferred_foot": None,
        "contract_until": None,
        "market_value": extract_market_value(page)
    }

    patterns = {
        "date_of_birth": r"Date of birth[:\s]*(.*)",
        "age": r"Age[:\s]*(\d+)",
        "nationality": r"Citizenship[:\s]*(.*)",
        "height": r"Height[:\s]*(.*)",
        "preferred_foot": r"Foot[:\s]*(.*)",
        "contract_until": r"Contract expires[:\s]*(.*)"
    }

    for key, pattern in patterns.items():
        match = re.search(pattern, body)

        if match:
            value = match.group(1).split("\n")[0].strip()
            player[key] = value

    return player


def main():

    df = pd.read_csv(INPUT_CSV, encoding="utf-8", encoding_errors="ignore")
    results = []

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False,
            slow_mo=50
        )

        page = browser.new_page()

        page.set_extra_http_headers({
            "User-Agent":
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/137.0 Safari/537.36"
        })

        total = len(df)

        for i, row in df.iterrows():

            try:

                print(f"\n[{i+1}/{total}]")

                data = scrape_player(page, row)

                results.append(data)

                if len(results) % 20 == 0:

                    pd.DataFrame(results).to_csv(
                        OUTPUT_CSV,
                        index=False
                    )

                    print("Auto saved.")

                time.sleep(random.uniform(1, 2))

            except Exception as e:

                print(e)

                continue

        browser.close()

    pd.DataFrame(results).to_csv(
        OUTPUT_CSV,
        index=False,
        encoding="utf-8-sig"
    )

    print("Finished!")


if __name__ == "__main__":
    main()