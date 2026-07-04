# # from playwright.sync_api import sync_playwright
# # from urllib.parse import urljoin
# # import pandas as pd

# # URL = "https://www.transfermarkt.com/premier-league/startseite/wettbewerb/GB1"


# # def main():
# #     with sync_playwright() as p:

# #         browser = p.chromium.launch(
# #             headless=False,
# #             slow_mo=100
# #         )

# #         # page = browser.new_page()
# #         context = browser.new_context(
# #             user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
# #             viewport={"width": 1920, "height": 1080}
# #         )

# #         page = context.new_page()

# #         # Pretend to be a normal browser
# #         page.set_extra_http_headers({
# #             "Accept-Language": "en-US,en;q=0.9"
# #         })

# #         try:
# #             page.get_by_role("button").filter(has_text="Accept").click(timeout=5000)
# #         except:
# #             print("Cookie popup not found.")
# #         page.goto(
# #             URL,
# #             wait_until="networkidle",
# #             timeout=60000
# #         )

# #         # Wait until the clubs table appears
# #         page.wait_for_selector("table.items")

# #         clubs = []

# #         rows = page.locator("table.items tbody tr")

# #         print("Rows found:", rows.count())

# #         for i in range(rows.count()):

# #             row = rows.nth(i)

# #             link = row.locator("td.hauptlink a").first

# #             if link.count() == 0:
# #                 continue

# #             name = link.inner_text().strip()

# #             href = link.get_attribute("href")

# #             url = urljoin("https://www.transfermarkt.com", href)

# #             clubs.append({
# #                 "club": name,
# #                 "url": url
# #             })

# #             print(clubs)

# #             df = pd.DataFrame(clubs)

# #             df.to_csv(
# #                 "scraper/output/clubs.csv",
# #                 index=False,
# #                 encoding="utf-8"
# #             )

# #             print(df.head())
# #         # print(page.title())
# #         # print(page.url)

# #         # html = page.content()

# #         # with open("scraper/output/premier_league.html", "w", encoding="utf-8") as f:
# #         #     f.write(html)
# #         browser.close()


# # if __name__ == "__main__":
# #     main()

# from playwright.sync_api import sync_playwright
# from urllib.parse import urljoin
# import pandas as pd
# import time

# URL = "https://www.transfermarkt.com/premier-league/startseite/wettbewerb/GB1"


# def main():
#     with sync_playwright() as p:

#         browser = p.chromium.launch(
#             headless=False,
#             slow_mo=100
#         )

#         context = browser.new_context(
#             user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
#             viewport={"width": 1920, "height": 1080},
#             locale="en-US"
#         )

#         page = context.new_page()

#         page.set_extra_http_headers({
#             "Accept-Language": "en-US,en;q=0.9"
#         })

#         print("Opening page...")
#         page.goto(
#             URL,
#             wait_until="networkidle",
#             timeout=60000
#         )

#         # Accept cookies if they appear
#         try:
#             page.get_by_role("button").filter(has_text="Accept").click(timeout=5000)
#             print("Cookie banner accepted.")
#         except:
#             print("No cookie banner.")

#         time.sleep(2)

#         print(f"\nPage Title: {page.title()}")
#         print(f"URL: {page.url}")

#         # Save HTML for debugging
#         with open(
#             "scraper/output/premier_league.html",
#             "w",
#             encoding="utf-8"
#         ) as f:
#             f.write(page.content())

#         # Debug: Show all tables
#         tables = page.locator("table.items")

#         print("\nTables found:", tables.count())

#         for i in range(tables.count()):
#             rows = tables.nth(i).locator("tbody tr").count()
#             print(f"Table {i}: {rows} rows")

#         # Use the first table (Club table)
#         club_table = tables.first

#         rows = club_table.locator("tbody tr")

#         clubs = {}

#         print("\nExtracting clubs...\n")

#         for i in range(rows.count()):

#             row = rows.nth(i)

#             link = row.locator("td.hauptlink a").first

#             if link.count() == 0:
#                 continue

#             name = link.inner_text().strip()

#             href = link.get_attribute("href")

#             if href is None:
#                 continue

#             full_url = urljoin(
#                 "https://www.transfermarkt.com",
#                 href
#             )

#             # Dictionary removes duplicates automatically
#             clubs[name] = full_url

#             print(name)
#         tables = page.locator("table.items")

#         for i in range(tables.count()):
#             print(i, tables.nth(i).locator("tbody tr").count())
#         boxes = page.locator("div.box")

#         for i in range(boxes.count()):
#             try:
#                 title = boxes.nth(i).locator("h2").inner_text()
#                 print(i, title)
#             except:
#                 pass

#         df = pd.DataFrame([
#             {
#                 "club": club,
#                 "url": url
#             }
#             for club, url in clubs.items()
#         ])

#         df.to_csv(
#             "scraper/output/clubs.csv",
#             index=False,
#             encoding="utf-8"
#         )

#         print("\n===================================")
#         print(f"Unique clubs: {len(df)}")
#         print("===================================\n")

#         print(df)

#         browser.close()


# if __name__ == "__main__":
#     main()
