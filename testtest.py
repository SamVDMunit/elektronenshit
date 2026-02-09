import cloudscraper
from bs4 import BeautifulSoup
import pandas as pd
import time


def scrape_wieler_master():
    # Using the exact URLs you confirmed work in browser
    teams = [
        "team/team-visma-lease-a-bike-2026",
        "team/uae-team-emirates-xrg-2026",
        "team/soudal-quick-step-2026",
        "team/red-bull-bora-hansgrohe-2026",
        "team/ineos-grenadiers-2026"
    ]

    # Create a scraper that bypasses Cloudflare/Bot blocks
    scraper = cloudscraper.create_scraper(
        browser={
            'browser': 'chrome',
            'platform': 'windows',
            'desktop': True
        }
    )

    all_riders = []

    for team_path in teams:
        url = f"https://www.procyclingstats.com/{team_path}/overview"
        print(f"Bypassing protection for: {url}")

        try:
            response = scraper.get(url, timeout=15)
            if response.status_code != 200:
                print(f"  [!] Blocked with status: {response.status_code}")
                continue

            soup = BeautifulSoup(response.text, 'html.parser')

            # This logic looks for ANY link to a rider profile on the team page
            count = 0
            for link in soup.select('a[href^="rider/"]'):
                rider_name = link.text.strip()
                # Clean out garbage (icons, small text, short strings)
                if len(rider_name) > 4 and not any(char.isdigit() for char in rider_name):
                    all_riders.append({
                        'Rider': rider_name,
                        'Team': team_path.split('/')[-1].replace('-2026', '').replace('-', ' ').title(),
                        'Profile': "https://www.procyclingstats.com/" + link['href']
                    })
                    count += 1

            print(f"  [+] Success: Found {count} riders.")
            time.sleep(3)  # Slow down to stay under the radar

        except Exception as e:
            print(f"  [!] Fatal Error: {e}")

    if all_riders:
        df = pd.DataFrame(all_riders).drop_duplicates(subset=['Rider'])
        df.to_excel("Wielermanager_2026_Master.xlsx", index=False)
        print(f"\n--- MISSION SUCCESS ---\n{len(df)} riders saved to Excel.")
    else:
        print("\n--- STILL ZERO ---")
        print("Your IP might be 'grey-listed'. Try using a VPN or your phone's hotspot.")


if __name__ == "__main__":
    scrape_wieler_master()