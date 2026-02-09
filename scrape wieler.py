import cloudscraper
from bs4 import BeautifulSoup
import pandas as pd
import time
from openpyxl import Workbook
from openpyxl.styles import PatternFill

# 1. Configuration: The specific races you want to track
TARGET_RACES = {
    "Omloop Nieuwsblad": "28-feb",
    "Kuurne-Brussel-Kuurne": "1-mrt",
    "Le Samyn": "3-mrt",
    "Strade Bianche": "7-mrt",
    "Nokere Koerse": "18-mrt",
    "Bredene Koksijde Classic": "20-mrt",
    "Milano-Sanremo": "21-mrt",
    "Classic Brugge-De Panne": "25-mrt",
    "E3 Saxo Classic": "27-mrt",
    "Gent-Wevelgem": "29-mrt",
    "Dwars door Vlaanderen": "1-apr",
    "Ronde van Vlaanderen": "5-apr",
    "Scheldeprijs": "8-apr",
    "Paris-Roubaix": "12-apr",
    "Ronde van Limburg": "15-apr",
    "Brabantse Pijl": "17-apr",
    "Amstel Gold Race": "19-apr",
    "La Flèche Wallonne": "22-apr",
    "Liège-Bastogne-Liège": "26-apr"
}


def get_rider_details(scraper, profile_url):
    """Bezoekt het profiel en scant de gehele pagina op tekst-matches."""
    try:
        response = scraper.get(profile_url, timeout=10)
        if response.status_code != 200:
            return "0", "Geen toegang"

        soup = BeautifulSoup(response.text, 'html.parser')
        page_text = soup.get_text(" ", strip=True)  # Pak alle tekst van de pagina

        # 1. PCS Punten ophalen via een bredere zoekopdracht
        points = "0"
        # Zoek naar de div die de 'pnt' class heeft, of zoek het label 'PCS'
        pnt_element = soup.select_one('div.pnt')
        if pnt_element:
            points = pnt_element.get_text(strip=True)
        else:
            # Fallback: zoek op tekst 'PCS' en pak het volgende element
            label = soup.find(string="PCS")
            if label:
                points = label.find_next().get_text(strip=True)

        # 2. Kalender ophalen via tekst-matching
        # We kijken specifiek in de container waar de resultaten/kalender staan
        schedule_list = []

        # We zoeken alle links die naar een race verwijzen
        all_links = soup.find_all('a', href=True)
        for link in all_links:
            if 'race/' in link['href']:
                race_name = link.get_text(strip=True)
                # Filter irrelevante zaken zoals 'more' of datums
                if len(race_name) > 3 and race_name not in schedule_list:
                    schedule_list.append(race_name)

        full_schedule_text = ", ".join(schedule_list)

        # Debugging: print even kort wat we vinden (optioneel)
        # print(f"      [Debug] Gevonden punten: {points}")

        return points, full_schedule_text

    except Exception as e:
        print(f"      [!] Fout bij {profile_url}: {e}")
        return "0", "Error"

def scrape_wieler_master():
    # Target teams for the 2026 season
    teams = [
        "team/team-visma-lease-a-bike-2026",
        "team/uae-team-emirates-xrg-2026",
        "team/soudal-quick-step-2026",
        "team/red-bull-bora-hansgrohe-2026",
        "team/ineos-grenadiers-2026"
    ]

    # Initialize scraper with browser headers
    scraper = cloudscraper.create_scraper(
        browser={'browser': 'chrome', 'platform': 'windows', 'desktop': True}
    )

    all_data = []
    seen_rider_urls = set()

    for team_path in teams:
        url = f"https://www.procyclingstats.com/{team_path}/overview"
        team_display_name = team_path.split('/')[-1].replace('-2026', '').replace('-', ' ').title()
        print(f"\n--- SCRAPING TEAM: {team_display_name} ---")

        try:
            response = scraper.get(url, timeout=15)
            soup = BeautifulSoup(response.text, 'html.parser')

            # Find the roster links by checking all tables
            roster_links = []
            for table in soup.find_all('table'):
                if "Rider" in table.text or "rider" in table.text:
                    links = table.select('a[href^="rider/"]')
                    if len(links) > 5:
                        roster_links = links
                        break

            # Fallback if table detection fails
            if not roster_links:
                roster_links = soup.select('a[href^="rider/"]')

            for link in roster_links:
                rider_url = "https://www.procyclingstats.com/" + link['href']

                # Prevent looping/duplicates
                if rider_url in seen_rider_urls:
                    continue

                rider_name = link.text.strip()
                # Filter out junk text (like numbers or icons)
                if len(rider_name) < 4 or any(char.isdigit() for char in rider_name):
                    continue

                print(f"  [+] Processing: {rider_name}")

                # Get the detailed stats
                points, schedule = get_rider_details(scraper, rider_url)

                # Check for target classics
                planned_classics = [r for r in TARGET_RACES.keys() if r.lower() in schedule.lower()]

                all_data.append({
                    'Rider': rider_name,
                    'Team': team_display_name,
                    'PCS Points': points,
                    'Target Classics Count': len(planned_classics),
                    'Specific Targets': ", ".join(planned_classics),
                    'Full Schedule': schedule,
                    'Profile': rider_url
                })

                seen_rider_urls.add(rider_url)
                time.sleep(1.5)  # Wait to avoid getting blocked

        except Exception as e:
            print(f"  [!] Error processing {team_path}: {e}")

    # --- SAVE TO EXCEL WITH FORMATTING ---
    if all_data:
        df = pd.DataFrame(all_data)
        file_name = "Wielermanager_2026_Master.xlsx"

        with pd.ExcelWriter(file_name, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Riders')

            workbook = writer.book
            worksheet = writer.sheets['Riders']

            # Highlight riders in yellow if they are racing your target classics
            yellow_fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")

            # Check row by row (starting at 2 because row 1 is header)
            for row_idx, row_data in enumerate(all_data, start=2):
                if row_data['Target Classics Count'] > 0:
                    # Color the Rider Name cell
                    worksheet.cell(row=row_idx, column=1).fill = yellow_fill

        print(f"\nMISSION SUCCESS: {len(df)} riders saved to {file_name}")
    else:
        print("\nMISSION FAILED: No data collected.")


if __name__ == "__main__":
    scrape_wieler_master()