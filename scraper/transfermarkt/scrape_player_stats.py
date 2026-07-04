from playwright.sync_api import sync_playwright
import pandas as pd
import time
import random
import re
import os
import chardet

# Input and output files
INPUT_CSV = "scraper/output/premier_league_players_clean.csv"
OUTPUT_CSV = "scraper/output/premier_league_players_stats.csv"

def detect_encoding(filepath):
    """
    Detect the encoding of a file.
    """
    try:
        with open(filepath, 'rb') as f:
            raw_data = f.read(10000)  # Read first 10KB
            result = chardet.detect(raw_data)
            return result['encoding']
    except Exception as e:
        print(f"  ⚠️ Could not detect encoding: {e}")
        return None

def read_csv_safe(filepath):
    """
    Read CSV with multiple encoding attempts.
    """
    # First, check if file exists
    if not os.path.exists(filepath):
        print(f"❌ File not found: {filepath}")
        return None
    
    # Check file size
    file_size = os.path.getsize(filepath)
    if file_size == 0:
        print(f"❌ File is empty: {filepath}")
        return None
    
    print(f"📊 File size: {file_size} bytes")
    
    # Try to detect encoding
    detected_encoding = detect_encoding(filepath)
    if detected_encoding:
        print(f"🔍 Detected encoding: {detected_encoding}")
    
    # List of encodings to try
    encodings = [
        detected_encoding,
        'utf-8',
        'utf-8-sig',
        'latin-1',
        'cp1252',
        'iso-8859-1',
        'cp1250',
        'mac_roman'
    ]
    
    # Remove None and duplicates
    encodings = [e for e in encodings if e is not None]
    encodings = list(dict.fromkeys(encodings))
    
    for encoding in encodings:
        try:
            print(f"  🔍 Trying encoding: {encoding}")
            df = pd.read_csv(filepath, encoding=encoding, on_bad_lines='skip')
            print(f"  ✅ Successfully read with {encoding} encoding")
            print(f"  📊 Loaded {len(df)} rows")
            return df
        except UnicodeDecodeError as e:
            print(f"  ❌ Failed with {encoding}: {e}")
            continue
        except Exception as e:
            print(f"  ❌ Other error with {encoding}: {e}")
            continue
    
    # If all fail, try reading as text with error handling
    print("  ⚠️ All encodings failed. Trying fallback method...")
    return read_csv_fallback(filepath)

def read_csv_fallback(filepath):
    """
    Fallback method to read CSV with error handling.
    """
    try:
        # Read file as binary
        with open(filepath, 'rb') as f:
            content = f.read()
        
        # Try to decode with different encodings, replacing errors
        for encoding in ['utf-8', 'latin-1', 'cp1252']:
            try:
                text = content.decode(encoding, errors='replace')
                # Remove invalid characters
                text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\r\t')
                
                # Split into lines
                lines = text.split('\n')
                if len(lines) < 2:
                    continue
                
                # Get header
                header = [h.strip() for h in lines[0].split(',') if h.strip()]
                
                # Parse data rows
                data = []
                for line in lines[1:]:
                    if line.strip():
                        # Handle quoted fields
                        values = []
                        in_quotes = False
                        current = ''
                        for char in line:
                            if char == '"':
                                in_quotes = not in_quotes
                            elif char == ',' and not in_quotes:
                                values.append(current.strip())
                                current = ''
                            else:
                                current += char
                        values.append(current.strip())
                        
                        # Ensure we have the same number of columns
                        while len(values) < len(header):
                            values.append('')
                        values = values[:len(header)]
                        
                        data.append(values)
                
                if data:
                    df = pd.DataFrame(data, columns=header)
                    print(f"  ✅ Successfully parsed with fallback method using {encoding}")
                    print(f"  📊 Loaded {len(df)} rows")
                    return df
            except:
                continue
        
        print("  ❌ Fallback method failed")
        return None
        
    except Exception as e:
        print(f"  ❌ Fallback error: {e}")
        return None

def check_and_fix_csv(filepath):
    """
    Check if the CSV is valid and fix common issues.
    """
    try:
        df = read_csv_safe(filepath)
        if df is None:
            return None
        
        # Check required columns
        if 'name' not in df.columns or 'url' not in df.columns:
            print(f"⚠️ Required columns not found. Available columns: {df.columns.tolist()}")
            # Try to find columns by similarity
            for col in df.columns:
                if 'name' in col.lower():
                    df.rename(columns={col: 'name'}, inplace=True)
                if 'url' in col.lower() or 'link' in col.lower():
                    df.rename(columns={col: 'url'}, inplace=True)
            
            # If still not found, create from data
            if 'name' not in df.columns:
                print("⚠️ Creating 'name' column from first column...")
                df['name'] = df.iloc[:, 0]
            if 'url' not in df.columns:
                print("⚠️ Creating 'url' column from last column...")
                df['url'] = df.iloc[:, -1]
        
        return df
        
    except Exception as e:
        print(f"❌ Error checking CSV: {e}")
        return None

def scrape_player_stats(page, player_url, player_name):
    """
    Scrape all available statistics for a single player from Transfermarkt.
    """
    print(f"  🔍 Scraping: {player_name}")
    
    try:
        # Navigate to player page
        page.goto(player_url, wait_until="domcontentloaded")
        time.sleep(2)
        
        # Get all text content from the page
        body_text = page.locator("body").inner_text()
        
        # Initialize stats dictionary with all possible fields
        stats = {
            # Basic information
            "name": player_name,
            "url": player_url,
            
            # Personal details
            "market_value": None,
            "position": None,
            "age": None,
            "nationality": None,
            "height": None,
            "preferred_foot": None,
            "contract_until": None,
            "date_of_birth": None,
            
            # Performance statistics
            "appearances": None,
            "goals": None,
            "assists": None,
            "minutes_played": None,
            "yellow_cards": None,
            "red_cards": None,
            "substitutions_in": None,
            "substitutions_out": None,
            "goals_per_match": None,
            "minutes_per_goal": None,
            "rating": None,
            
            # Additional stats
            "clean_sheets": None,
            "goals_conceded": None,
            "penalties_scored": None,
            "hat_tricks": None,
            "own_goals": None,
        }
        
        # Extract basic info using regex patterns
        patterns = {
            "market_value": r'Market value[:\s]*([€£$]?[\d,.]+[mMbB]?)',
            "position": r'Position[:\s]*([^\n]+)',
            "age": r'Age[:\s]*(\d+)',
            "nationality": r'Nationality[:\s]*([^\n]+)',
            "height": r'Height[:\s]*([^\n]+)',
            "preferred_foot": r'Foot[:\s]*([^\n]+)',
            "contract_until": r'Contract expires[:\s]*([^\n]+)',
            "date_of_birth": r'Date of birth[:\s]*([^\n]+)',
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, body_text)
            if match:
                value = match.group(1).strip()
                stats[key] = value
        
        # Extract performance stats from the page
        performance_patterns = {
            "appearances": r'Appearances?[:\s]*(\d+)',
            "goals": r'Goals[:\s]*(\d+)',
            "assists": r'Assists[:\s]*(\d+)',
            "minutes_played": r'Minutes played[:\s]*([\d,]+)',
            "yellow_cards": r'Yellow cards?[:\s]*(\d+)',
            "red_cards": r'Red cards?[:\s]*(\d+)',
            "substitutions_in": r'Substitutions in[:\s]*(\d+)',
            "substitutions_out": r'Substitutions out[:\s]*(\d+)',
            "goals_per_match": r'Goals per match[:\s]*([\d.]+)',
            "minutes_per_goal": r'Minutes per goal[:\s]*([\d,]+)',
            "clean_sheets": r'Clean sheets?[:\s]*(\d+)',
            "goals_conceded": r'Goals conceded[:\s]*(\d+)',
            "penalties_scored": r'Penalties scored[:\s]*(\d+)',
            "hat_tricks": r'Hat[- ]tricks?[:\s]*(\d+)',
            "own_goals": r'Own goals?[:\s]*(\d+)',
        }
        
        for key, pattern in performance_patterns.items():
            match = re.search(pattern, body_text)
            if match:
                value = match.group(1)
                if value:
                    value = value.replace(',', '').strip()
                    try:
                        if '.' in value:
                            stats[key] = float(value)
                        else:
                            stats[key] = int(value)
                    except:
                        stats[key] = value
        
        # Convert any string values to appropriate types
        for key in stats:
            if stats[key] and isinstance(stats[key], str):
                cleaned = re.sub(r'[^\d.]', '', stats[key])
                if cleaned and cleaned != '.':
                    try:
                        if '.' in cleaned:
                            stats[key] = float(cleaned)
                        else:
                            stats[key] = int(cleaned)
                    except:
                        pass
        
        # Calculate derived metrics
        if stats["appearances"] and stats["goals"] and stats["appearances"] > 0:
            try:
                if isinstance(stats["appearances"], (int, float)) and isinstance(stats["goals"], (int, float)):
                    stats["goals_per_match"] = round(stats["goals"] / stats["appearances"], 2)
            except:
                pass
        
        if stats["minutes_played"] and stats["goals"] and stats["goals"] > 0:
            try:
                if isinstance(stats["minutes_played"], (int, float)) and isinstance(stats["goals"], (int, float)):
                    stats["minutes_per_goal"] = round(stats["minutes_played"] / stats["goals"], 2)
            except:
                pass
        
        return stats
        
    except Exception as e:
        print(f"  ❌ Error scraping {player_name}: {e}")
        return None

def main():
    """
    Main function to scrape all players from the cleaned CSV.
    """
    print("=" * 60)
    print("🏃 STARTING TRANSFERMARKT STATS SCRAPER")
    print("=" * 60)
    
    # Check if input file exists
    if not os.path.exists(INPUT_CSV):
        print(f"\n❌ Input file not found: {INPUT_CSV}")
        print("📋 Please run clean_player_list.py first to create the cleaned list.")
        return
    
    # Read the player list with safe encoding
    print(f"\n📖 Reading {INPUT_CSV}...")
    df = check_and_fix_csv(INPUT_CSV)
    
    if df is None or len(df) == 0:
        print(f"\n❌ Could not read {INPUT_CSV} or it's empty.")
        return
    
    print(f"\n✅ Successfully loaded {len(df)} players")
    print(f"📋 Columns: {df.columns.tolist()}")
    
    # Show preview of the data
    print("\n📋 Preview of the data:")
    print(df[['name']].head(10))
    
    # Remove rows with missing URLs
    df = df.dropna(subset=['url'])
    print(f"\n✅ {len(df)} players with valid URLs")
    
    # Optional: Limit for testing
    # Uncomment to test with just 10 players
    # df = df.head(10)
    # print(f"🧪 TEST MODE: Scraping only {len(df)} players")
    
    # Results storage
    results = []
    failed_players = []
    checkpoint_interval = 5
    
    # Start scraping with Playwright
    with sync_playwright() as p:
        print("\n🌐 Launching browser...")
        
        browser = p.chromium.launch(
            headless=False,
            slow_mo=50
        )
        
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
            locale="en-US"
        )
        
        page = context.new_page()
        
        page.set_extra_http_headers({
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
        })
        
        total = len(df)
        print(f"\n📊 Starting to scrape {total} players...\n")
        
        for i, row in df.iterrows():
            try:
                player_name = row['name']
                player_url = row['url']
                
                print(f"\n📝 [{i+1}/{total}] {player_name}")
                
                stats = scrape_player_stats(page, player_url, player_name)
                
                if stats:
                    results.append(stats)
                    print(f"  ✅ Success! Got data points")
                    print(f"     - Position: {stats.get('position', 'N/A')}")
                    print(f"     - Market Value: {stats.get('market_value', 'N/A')}")
                    print(f"     - Appearances: {stats.get('appearances', 'N/A')}")
                    print(f"     - Goals: {stats.get('goals', 'N/A')}")
                else:
                    print(f"  ❌ Failed to scrape {player_name}")
                    failed_players.append(player_name)
                
                # Save checkpoint periodically
                if len(results) % checkpoint_interval == 0 and len(results) > 0:
                    print(f"\n  💾 Saving checkpoint ({len(results)} players)...")
                    pd.DataFrame(results).to_csv(OUTPUT_CSV, index=False, encoding='utf-8')
                    print(f"  ✅ Checkpoint saved")
                
                delay = random.uniform(2, 4)
                print(f"  ⏳ Waiting {delay:.1f} seconds...")
                time.sleep(delay)
                
            except Exception as e:
                print(f"  ❌ Error processing {row.get('name', 'Unknown')}: {e}")
                failed_players.append(row.get('name', 'Unknown'))
                continue
        
        browser.close()
    
    # Save final results
    if results:
        final_df = pd.DataFrame(results)
        final_df.to_csv(OUTPUT_CSV, index=False, encoding='utf-8')
        
        print("\n" + "=" * 60)
        print("🎉 SCRAPING COMPLETE!")
        print("=" * 60)
        print(f"\n📊 Results Summary:")
        print(f"   - Total players processed: {total}")
        print(f"   - Successfully scraped: {len(results)}")
        print(f"   - Failed: {len(failed_players)}")
        print(f"   - Success rate: {(len(results)/total)*100:.1f}%")
        
        if failed_players and len(failed_players) <= 20:
            print(f"\n⚠️ Failed players:")
            for name in failed_players:
                print(f"     - {name}")
        elif failed_players:
            print(f"\n⚠️ {len(failed_players)} players failed. Check the log for details.")
        
        print(f"\n💾 Data saved to: {OUTPUT_CSV}")
        
        print(f"\n📋 Preview of scraped data:")
        print(final_df.head())
        
    else:
        print("\n❌ No data was scraped. Please check:")
        print("   1. The internet connection")
        print("   2. Transfermarkt accessibility")
        print("   3. The player URLs in the CSV")

if __name__ == "__main__":
    # Install chardet if not already installed
    try:
        import chardet
    except ImportError:
        print("📦 Installing chardet for encoding detection...")
        import subprocess
        subprocess.check_call(['pip', 'install', 'chardet'])
        import chardet
    
    main()