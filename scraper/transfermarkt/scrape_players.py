from playwright.sync_api import sync_playwright
from urllib.parse import urljoin
import pandas as pd
import time

BASE_URL = "https://www.transfermarkt.com"


def extract_player(page, url, club_name):
    try:
        page.goto(url, wait_until="networkidle")

        name = page.locator("h1").inner_text().strip()

        data = {
            "name": name,
            "club": club_name,
            "url": url,
            "age": None,
            "nationality": None,
            "height": None,
            "position": None,
            "preferred_foot": None,
            "contract_until": None,
            "market_value": None
        }

        rows = page.locator("table.player-info tr")

        for i in range(rows.count()):
            row = rows.nth(i)

            try:
                key = row.locator("th").inner_text().strip().lower()
                value = row.locator("td").inner_text().strip()

                if "age" in key:
                    data["age"] = value

                elif "nationality" in key:
                    data["nationality"] = value

                elif "height" in key:
                    data["height"] = value

                elif "position" in key:
                    data["position"] = value

                elif "foot" in key:
                    data["preferred_foot"] = value

                elif "contract" in key:
                    data["contract_until"] = value

                elif "market value" in key:
                    data["market_value"] = value

            except:
                continue

        return data

    except Exception as e:
        print(f"❌ Player error: {url} -> {e}")
        return None


def extract_players_from_club(page, club_name, club_url):
    print(f"\n🏟 Scraping club: {club_name}")

    page.goto(club_url, wait_until="networkidle")

    players = []

    rows = page.locator("table.items tbody tr")

    for i in range(rows.count()):
        row = rows.nth(i)

        link = row.locator("td.hauptlink a").first

        if link.count() == 0:
            continue

        href = link.get_attribute("href")
        if not href:
            continue

        player_url = urljoin(BASE_URL, href)
        players.append(player_url)

    players = list(set(players))

    print(f"✔ Players found: {len(players)}")

    return players


def main():

    clubs_df = pd.read_csv("scraper/output/clubs.csv")

    all_players = []

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=False, slow_mo=50)
        page = browser.new_page()

        for idx, row in clubs_df.iterrows():

            club_name = row["club"]
            club_url = row["url"]

            player_urls = extract_players_from_club(page, club_name, club_url)

            for i, player_url in enumerate(player_urls):

                print(f"   ➜ {club_name} | {i+1}/{len(player_urls)}")

                data = extract_player(page, player_url, club_name)

                if data:
                    all_players.append(data)

                time.sleep(0.5)

        browser.close()

    df = pd.DataFrame(all_players)

    df.to_csv(
        "scraper/output/premier_league_players.csv",
        index=False,
        encoding="utf-8"
    )

    print("\n🎉 DONE")
    print(f"Total players scraped: {len(df)}")


if __name__ == "__main__":
    main()