import pandas as pd
from playwright.sync_api import sync_playwright
from urllib.parse import urljoin
import time

# Define your 4 leagues here
LEAGUES = {
    "premier_league": "https://www.transfermarkt.com/premier-league/startseite/wettbewerb/GB1",
    "la_liga": "https://www.transfermarkt.com/laliga/startseite/wettbewerb/ES1",
    "bundesliga": "https://www.transfermarkt.com/bundesliga/startseite/wettbewerb/L1",
    "serie_a": "https://www.transfermarkt.com/serie-a/startseite/wettbewerb/IT1"
}


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=100)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
            locale="en-US"
        )
        page = context.new_page()
        page.set_extra_http_headers({"Accept-Language": "en-US,en;q=0.9"})

        # Loop through each league
        for league_name, url in LEAGUES.items():
            print(f"\n--- Scraping {league_name} ---")
            page.goto(url, wait_until="networkidle", timeout=60000)

            # Handle cookie popups
            try:
                page.get_by_role("button").filter(has_text="Accept").click(timeout=5000)
                print("Cookie banner accepted.")
            except:
                print("No cookie banner.")

            time.sleep(2)

            clubs = {}
            tables = page.locator("table.items")
            if tables.count() == 0:
                print(f"❌ Could not find clubs table for {league_name}")
                continue

            club_table = tables.first
            rows = club_table.locator("tbody tr")

            for i in range(rows.count()):
                row = rows.nth(i)
                link = row.locator("td.hauptlink a").first
                if link.count() == 0: continue

                name = link.inner_text().strip()
                href = link.get_attribute("href")
                if href is None: continue

                full_url = urljoin("https://www.transfermarkt.com", href)
                clubs[name] = full_url

            # Save to a unique file for each league
            df = pd.DataFrame([{"club": club, "url": url} for club, url in clubs.items()])
            output_file = f"scraper/output/{league_name}_clubs.csv"
            df.to_csv(output_file, index=False, encoding="utf-8")
            print(f"✅ Saved {len(df)} clubs to {output_file}")

        browser.close()
        print("\n🎉 Finished scraping all leagues!")


if __name__ == "__main__":
    main()