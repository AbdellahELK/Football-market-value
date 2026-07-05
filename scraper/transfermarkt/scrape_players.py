from playwright.sync_api import sync_playwright
from urllib.parse import urljoin
import pandas as pd
import time
import os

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
    # The same 4 leagues we defined earlier
    LEAGUES = ["premier_league", "la_liga", "bundesliga", "serie_a"]
    all_leagues_players = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=50)
        page = browser.new_page()

        # Loop through each league
        for league_name in LEAGUES:
            clubs_file = f"scraper/output/{league_name}_clubs.csv"

            if not os.path.exists(clubs_file):
                print(f"⚠️ {clubs_file} not found. Skipping {league_name}.")
                continue

            print(f"\n🏟️ Starting league: {league_name}")
            clubs_df = pd.read_csv(clubs_file)
            league_players = []

            for idx, row in clubs_df.iterrows():
                club_name = row["club"]
                club_url = row["url"]

                player_urls = extract_players_from_club(page, club_name, club_url)

                for i, player_url in enumerate(player_urls):
                    print(f" ➜ {club_name} | {i + 1}/{len(player_urls)}")
                    data = extract_player(page, player_url, club_name)
                    if data:
                        # Add a column so you know which league the player is from!
                        data["league"] = league_name
                        league_players.append(data)
                    time.sleep(0.5)

            # Save individual league file
            df_league = pd.DataFrame(league_players)
            df_league.to_csv(f"scraper/output/{league_name}_players.csv", index=False, encoding="utf-8")
            print(f"✅ Saved {len(df_league)} players for {league_name}")

            # Add to our master list
            all_leagues_players.extend(league_players)

        browser.close()

    # Save a combined file for all leagues
    df_all = pd.DataFrame(all_leagues_players)
    df_all.to_csv("scraper/output/all_leagues_players.csv", index=False, encoding="utf-8")
    print(f"\n🎉 DONE! Total players scraped across all leagues: {len(df_all)}")


if __name__ == "__main__":
    main()