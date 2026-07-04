from playwright.sync_api import sync_playwright
import pandas as pd
import json
import time
import random

INPUT_CSV = "scraper/output/premier_league_players_details.csv"
OUTPUT_CSV = "scraper/output/premier_league_players_stats.csv"


def extract_json_data(page):
    """
    SofaScore stores all data in __NEXT_DATA__ JSON
    """
    try:
        script = page.locator("script#__NEXT_DATA__").inner_text()
        data = json.loads(script)
        return data
    except Exception as e:
        print("JSON extract error:", e)
        return None


def parse_stats(data):
    """
    Extract useful football stats from SofaScore JSON
    """
    try:
        player = data["props"]["pageProps"]["player"]

        stats = {
            "name": player.get("name"),
            "position": player.get("position"),
            "team": player.get("team", {}).get("name"),
            "rating": player.get("averageRating"),
            "height": player.get("height"),
            "preferredFoot": player.get("preferredFoot"),
            "country": player.get("country", {}).get("name"),
        }

        # career stats (if available)
        try:
            career = player.get("career", [])
            if career:
                latest = career[-1]
                stats.update({
                    "season_matches": latest.get("appearances"),
                    "season_goals": latest.get("goals"),
                    "season_assists": latest.get("assists"),
                    "minutes": latest.get("minutesPlayed"),
                })
        except:
            pass

        return stats

    except Exception as e:
        print("Parse error:", e)
        return None


def build_sofascore_url(player_name):
    """
    Simple search URL (SofaScore uses search pages)
    """
    name = player_name.replace(" ", "-")
    return f"https://www.sofascore.com/search?q={name}"


def main():
    df = pd.read_csv(INPUT_CSV)

    results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        for i, row in df.iterrows():
            try:
                name = row["name"]

                print(f"[{i+1}/{len(df)}] {name}")

                url = build_sofascore_url(name)

                page.goto(url, wait_until="domcontentloaded")
                time.sleep(2)

                # click first result
                try:
                    page.locator("a").first.click()
                    page.wait_for_load_state("networkidle")
                except:
                    continue

                data = extract_json_data(page)
                if not data:
                    continue

                stats = parse_stats(data)
                if stats:
                    stats["input_name"] = name
                    results.append(stats)

                # auto-save
                if len(results) % 10 == 0:
                    pd.DataFrame(results).to_csv(OUTPUT_CSV, index=False)
                    print("Saved checkpoint")

                time.sleep(random.uniform(1, 2))

            except Exception as e:
                print("Error:", e)
                continue

        browser.close()

    pd.DataFrame(results).to_csv(OUTPUT_CSV, index=False)
    print("DONE")


if __name__ == "__main__":
    main()