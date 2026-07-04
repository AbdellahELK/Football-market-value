import pandas as pd
import os
import codecs

INPUT_CSV = "scraper/output/premier_league_players_new.csv"
OUTPUT_CSV = "scraper/output/premier_league_players_clean.csv"

def detect_encoding_simple(filepath):
    """
    Simple encoding detection without chardet.
    """
    # Try common encodings
    encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252', 'iso-8859-1']
    
    for encoding in encodings:
        try:
            with open(filepath, 'r', encoding=encoding) as f:
                f.read()
            return encoding
        except UnicodeDecodeError:
            continue
        except Exception:
            continue
    
    return None

def read_csv_with_encoding(filepath):
    """
    Read CSV with automatic encoding detection.
    """
    # Check if file exists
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
    detected_encoding = detect_encoding_simple(filepath)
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
    
    # Try each encoding
    for enc in encodings:
        try:
            print(f"  🔍 Trying encoding: {enc}")
            df = pd.read_csv(filepath, encoding=enc, on_bad_lines='skip')
            print(f"  ✅ Successfully read with {enc} encoding")
            print(f"  📊 Loaded {len(df)} rows")
            return df
        except UnicodeDecodeError as e:
            print(f"  ❌ Failed with {enc}: {e}")
            continue
        except Exception as e:
            print(f"  ❌ Other error with {enc}: {e}")
            continue
    
    # If all fail, try reading as text with error handling
    print("  ⚠️ All encodings failed. Trying fallback method...")
    return read_csv_fallback(filepath)

def read_csv_fallback(filepath):
    """
    Fallback method to read CSV with error handling.
    """
    try:
        # Try to read with different encodings, replacing errors
        for encoding in ['utf-8', 'latin-1', 'cp1252']:
            try:
                # Read with error replacement
                with open(filepath, 'r', encoding=encoding, errors='replace') as f:
                    content = f.read()
                
                # Remove invalid characters (keep only printable characters)
                content = ''.join(char for char in content if ord(char) >= 32 or char in '\n\r\t')
                
                # Split into lines
                lines = content.split('\n')
                if len(lines) < 2:
                    continue
                
                # Parse header - handle quoted fields
                header_line = lines[0].strip()
                header = []
                in_quotes = False
                current = ''
                for char in header_line:
                    if char == '"':
                        in_quotes = not in_quotes
                    elif char == ',' and not in_quotes:
                        header.append(current.strip())
                        current = ''
                    else:
                        current += char
                header.append(current.strip())
                header = [h for h in header if h]  # Remove empty headers
                
                # Parse data rows
                data = []
                for line in lines[1:]:
                    if line.strip():
                        # Handle quoted fields in data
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
                
                if data and header:
                    df = pd.DataFrame(data, columns=header)
                    print(f"  ✅ Successfully parsed with fallback method using {encoding}")
                    print(f"  📊 Loaded {len(df)} rows")
                    return df
            except Exception as e:
                print(f"  ❌ Fallback with {encoding} failed: {e}")
                continue
        
        print("  ❌ All fallback methods failed")
        return None
        
    except Exception as e:
        print(f"  ❌ Fallback error: {e}")
        return None

def clean_player_list():
    """
    Remove duplicate players and clean the data.
    """
    print("=" * 60)
    print("🧹 CLEANING PLAYER LIST")
    print("=" * 60)
    
    # Check if input file exists
    if not os.path.exists(INPUT_CSV):
        print(f"\n❌ Input file not found: {INPUT_CSV}")
        print("📋 Please make sure the file exists.")
        return None
    
    # Read the CSV
    print(f"\n📖 Reading {INPUT_CSV}...")
    df = read_csv_with_encoding(INPUT_CSV)
    
    if df is None:
        print("\n❌ Could not read the CSV file.")
        print("💡 Possible issues:")
        print("   - The file might be corrupted")
        print("   - The file might be in a different format")
        print("   - The file might be empty")
        return None
    
    if len(df) == 0:
        print("\n❌ The CSV file is empty.")
        return None
    
    print(f"\n📊 Original data:")
    print(f"   - Total rows: {len(df)}")
    print(f"   - Columns: {df.columns.tolist()}")
    
    # Show first few rows
    print("\n📋 Original data preview (first 10 rows):")
    print(df.head(10))
    
    # Check required columns
    if 'name' not in df.columns and 'url' not in df.columns:
        print("\n⚠️ Required columns 'name' and 'url' not found.")
        print("📋 Available columns:", df.columns.tolist())
        
        # Try to find columns by similarity
        name_col = None
        url_col = None
        
        for col in df.columns:
            col_lower = col.lower()
            if 'name' in col_lower or 'player' in col_lower:
                name_col = col
            if 'url' in col_lower or 'link' in col_lower:
                url_col = col
        
        if name_col and url_col:
            print(f"✅ Found matching columns: '{name_col}' -> 'name', '{url_col}' -> 'url'")
            df.rename(columns={name_col: 'name', url_col: 'url'}, inplace=True)
        else:
            print("\n❌ Could not find required columns. Please check the CSV structure.")
            return None
    
    # Check for duplicates
    print("\n🔍 Checking for duplicates...")
    
    # Check duplicates by name
    name_duplicates = df[df.duplicated(subset=['name'], keep=False)]
    if not name_duplicates.empty:
        print(f"⚠️ Found {len(name_duplicates)} duplicate entries by name")
        
        # Show examples of duplicates
        duplicate_examples = name_duplicates.groupby('name').size().sort_values(ascending=False).head(10)
        print("\n📋 Examples of duplicate names:")
        for name, count in duplicate_examples.items():
            print(f"   - '{name}' appears {count} times")
    else:
        print("✅ No duplicates found by name")
    
    # Check duplicates by URL
    url_duplicates = df[df.duplicated(subset=['url'], keep=False)]
    if not url_duplicates.empty:
        print(f"⚠️ Found {len(url_duplicates)} duplicate entries by URL")
    else:
        print("✅ No duplicates found by URL")
    
    # Remove duplicates - keep first occurrence
    print("\n🧹 Removing duplicates...")
    df_clean = df.drop_duplicates(subset=['name'], keep='first')
    print(f"   - After removing name duplicates: {len(df_clean)} unique players")
    
    df_clean = df_clean.drop_duplicates(subset=['url'], keep='first')
    print(f"   - After removing URL duplicates: {len(df_clean)} unique players")
    
    # Remove rows with missing URLs or names
    original_count = len(df_clean)
    df_clean = df_clean.dropna(subset=['url', 'name'])
    print(f"   - After removing missing data: {len(df_clean)} players")
    
    # Remove any rows where name or URL is empty string
    df_clean = df_clean[df_clean['name'].str.strip() != '']
    df_clean = df_clean[df_clean['url'].str.strip() != '']
    print(f"   - After removing empty strings: {len(df_clean)} players")
    
    # Sort by name
    df_clean = df_clean.sort_values('name').reset_index(drop=True)
    
    # Save the cleaned list
    print(f"\n💾 Saving cleaned list to: {OUTPUT_CSV}")
    df_clean.to_csv(OUTPUT_CSV, index=False, encoding='utf-8')
    
    # Show summary
    print("\n" + "=" * 60)
    print("📊 CLEANING SUMMARY")
    print("=" * 60)
    print(f"\n   - Original players: {len(df)}")
    print(f"   - Cleaned players: {len(df_clean)}")
    print(f"   - Removed duplicates: {len(df) - len(df_clean)}")
    print(f"   - Success rate: {(len(df_clean)/len(df))*100:.1f}%")
    
    # Show preview
    print(f"\n📋 Preview of cleaned data (first 20 players):")
    for idx, row in df_clean.head(20).iterrows():
        print(f"   {idx+1}. {row['name']}")
    
    if len(df_clean) > 20:
        print(f"   ... and {len(df_clean) - 20} more players")
    
    print(f"\n✅ Cleaning complete! Data saved to: {OUTPUT_CSV}")
    
    return df_clean

if __name__ == "__main__":
    clean_player_list()