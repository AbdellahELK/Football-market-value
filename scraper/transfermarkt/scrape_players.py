import pandas as pd
from playwright.sync_api import sync_playwright
from urllib.parse import urljoin
import time
import re
import os


def extract_players_from_club(page, club_name, club_url):
    """Extrait les URLs des joueurs depuis la page d'un club"""
    print(f"🏟️ Extraction des joueurs de {club_name}...")

    try:
        page.goto(club_url, wait_until="networkidle", timeout=60000)
        time.sleep(2)

        # Gérer les cookies
        try:
            page.get_by_role("button").filter(has_text="Accept").click(timeout=5000)
        except:
            pass

        # Trouver le tableau des joueurs
        player_links = []

        # Sélecteur pour les liens des joueurs
        links = page.locator("table.items a[href*='/profil/spieler/']")
        count = links.count()

        for i in range(count):
            link = links.nth(i)
            href = link.get_attribute("href")
            if href:
                full_url = urljoin("https://www.transfermarkt.com", href)
                if full_url not in player_links:
                    player_links.append(full_url)

        print(f"  ✓ {len(player_links)} joueurs trouvés")
        return player_links

    except Exception as e:
        print(f"  ❌ Erreur: {e}")
        return []


def extract_player(page, player_url, club_name):
    """Extrait les détails d'un joueur depuis sa page de profil"""
    try:
        page.goto(player_url, wait_until="domcontentloaded", timeout=60000)
        time.sleep(1)

        # Gérer les cookies
        try:
            page.get_by_role("button").filter(has_text="Accept").click(timeout=3000)
        except:
            pass

        # Extraire le nom
        name = ""
        try:
            name_elem = page.locator("h1[data-extend]").first
            name = name_elem.inner_text().strip()
            # Retirer le numéro de maillot s'il y en a un
            name = re.sub(r'^#\d+\s*', '', name)
        except:
            name = player_url.split('/')[-2].replace('-', ' ').title()

        # Extraire l'âge
        age = ""
        try:
            age_elem = page.locator("span#yw1").first
            age_text = age_elem.inner_text()
            age_match = re.search(r'(\d+)', age_text)
            if age_match:
                age = int(age_match.group(1))
        except:
            pass

        # Extraire la date de naissance et calculer l'âge si pas trouvé
        if not age:
            try:
                birth_elem = page.locator("span[data-extend]").filter(has_text="Date of birth").first
                birth_text = birth_elem.inner_text()
                # Chercher le format "MMM DD, YYYY" ou "DD.MM.YYYY"
                date_match = re.search(r'(\d{1,2})[./](\d{1,2})[./](\d{4})', birth_text)
                if date_match:
                    from datetime import datetime
                    birth_date = datetime(int(date_match.group(3)), int(date_match.group(2)), int(date_match.group(1)))
                    today = datetime.now()
                    age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
            except:
                pass

        # Extraire la nationalité
        nationality = ""
        try:
            nat_elem = page.locator("div[data-extend]").filter(has_text="Nationality").first
            nat_img = nat_elem.locator("img").first
            nationality = nat_img.get_attribute("title") or nat_img.get_attribute("alt")
        except:
            pass

        # Extraire la taille
        height = ""
        try:
            height_elem = page.locator("span[data-extend]").filter(has_text="Height").first
            height_text = height_elem.inner_text()
            height_match = re.search(r'(\d+)[,.]?(\d*)', height_text)
            if height_match:
                height_cm = height_match.group(1)
                if len(height_cm) == 1:  # Format "1,80 m"
                    height_cm = height_cm + height_match.group(2).ljust(2, '0')
                height = int(height_cm)
        except:
            pass

        # Extraire la position
        position = ""
        try:
            pos_elem = page.locator("dd.detail-position__text").first
            position = pos_elem.inner_text().strip()
        except:
            try:
                pos_elem = page.locator("div[data-extend]").filter(has_text="Position").first
                position = pos_elem.inner_text().strip()
            except:
                pass

        # Extraire le pied préféré
        preferred_foot = ""
        try:
            foot_elem = page.locator("div[data-extend]").filter(has_text="Foot").first
            foot_text = foot_elem.inner_text().strip()
            if "right" in foot_text.lower():
                preferred_foot = "right"
            elif "left" in foot_text.lower():
                preferred_foot = "left"
            else:
                preferred_foot = foot_text
        except:
            pass

        # Extraire la date de fin de contrat
        contract_until = ""
        try:
            contract_elem = page.locator("div[data-extend]").filter(has_text="Contract until").first
            contract_text = contract_elem.inner_text()
            contract_match = re.search(r'(\d{4})', contract_text)
            if contract_match:
                contract_until = contract_match.group(1)
        except:
            pass

        # Extraire la valeur de marché
        market_value = ""
        try:
            value_elem = page.locator("div.tm-player-market-value-development__current-value").first
            value_text = value_elem.inner_text()

            # Parser la valeur (ex: "€15.00m", "€800k", "€1.5m")
            value_text = value_text.replace('€', '').replace(',', '.').strip()

            if 'm' in value_text.lower():
                market_value = float(re.search(r'([\d.]+)', value_text).group(1))
            elif 'k' in value_text.lower():
                market_value = float(re.search(r'([\d.]+)', value_text).group(1)) / 1000
            elif value_text.replace('.', '').isdigit():
                market_value = float(value_text) / 1000000
        except:
            pass

        return {
            'name': name,
            'club': club_name,
            'url': player_url,
            'age': age,
            'nationality': nationality,
            'height': height,
            'position': position,
            'preferred_foot': preferred_foot,
            'contract_until': contract_until,
            'market_value': market_value
        }

    except Exception as e:
        print(f"  ❌ Erreur lors de l'extraction de {player_url}: {e}")
        return None


def main():
    LEAGUES = ["premier_league", "la_liga", "bundesliga", "serie_a"]
    all_leagues_players = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=50)
        page = browser.new_page()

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
                        data["league"] = league_name
                        league_players.append(data)
                    time.sleep(0.5)

            df_league = pd.DataFrame(league_players)
            df_league.to_csv(f"scraper/output/{league_name}_players.csv", index=False, encoding="utf-8")
            print(f"✅ Saved {len(df_league)} players for {league_name}")

            all_leagues_players.extend(league_players)

        browser.close()

    df_all = pd.DataFrame(all_leagues_players)
    df_all.to_csv("scraper/output/all_leagues_players.csv", index=False, encoding="utf-8")
    print(f"\n🎉 DONE! Total players scraped across all leagues: {len(df_all)}")


if __name__ == "__main__":
    main()