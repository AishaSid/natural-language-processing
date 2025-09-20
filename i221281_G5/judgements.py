import requests
from bs4 import BeautifulSoup
import json
import os
from datetime import datetime
from urllib.parse import urljoin

BASE_URL = "https://www.federalshariatcourt.gov.pk/en/leading-judgements/"
OUTPUT_JSON = "leading_judgements.json"
DOWNLOAD_DIR = "PDFs_i221281/LeadingJudgements"

# -------------------------------------------------
# Scrape leading judgements
# -------------------------------------------------
def scrape_leading_judgements(limit=20):
    print(f"Fetching {BASE_URL} ...")
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    try:
        response = requests.get(BASE_URL, timeout=60, headers=headers)
        response.raise_for_status()  # Raise an exception for bad status codes
    except requests.exceptions.RequestException as e:
        print(f"❌ Error fetching {BASE_URL}: {e}")
        return []
    
    response.encoding = "utf-8"
    soup = BeautifulSoup(response.text, "lxml")

    table = soup.find("table")
    if not table:
        print("❌ Could not find table of leading judgements.")
        return []

    rows = table.find_all("tr")[1:]  # skip header row
    judgements = []
    count = 0

    for row in rows:
        cols = row.find_all("td")
        if len(cols) < 4:
            continue

        s_no = cols[0].get_text(strip=True).rstrip(".")
        title = cols[1].get_text(" ", strip=True)
        reference = cols[2].get_text(" ", strip=True).replace("\n", " ").strip()

        # Extract PDF link
        link_tag = cols[3].find("a")
        pdf_url_details = {
            "url": "NA",
            "file_name": "NA",
            "status": "Not Available"
        }
        if link_tag and "href" in link_tag.attrs:
            pdf_url_details["url"] = urljoin(BASE_URL, link_tag['href'])
            pdf_url_details["file_name"] = f"{s_no}_{title[:50].replace(' ', '_').replace('/', '-')}.pdf"
            pdf_url_details["status"] = "Available"


        judgements.append({
            "s_no": s_no,
            "title": title,
            "reference": reference,
            "pdf_url": pdf_url_details
        })

        count += 1
        print(f"✅ Scraped judgement {s_no}: {title}")
        if count >= limit:
            break

    return judgements

# -------------------------------------------------
# Save judgements to JSON
# -------------------------------------------------
def save_to_json(judgements):
    output = {
        "metadata": {
            "file_name": OUTPUT_JSON,
            "file_type": "json",
            "total_judgements": len(judgements),
            "created_on": datetime.today().strftime("%Y-%m-%d"),
            "source": "Federal Shariat Court - Leading Judgements",
            "description": "This file contains structured data for leading judgements including title, reference, date of decision, and PDF link."
        },
        "judgements": judgements
    }

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"🎉 Saved {len(judgements)} leading judgements to {OUTPUT_JSON}")

# -------------------------------------------------
# Download judgement PDFs
# -------------------------------------------------
def download_pdfs(judgements):
    if not os.path.exists(DOWNLOAD_DIR):
        os.makedirs(DOWNLOAD_DIR)

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    for j in judgements:
        if j["pdf_url"]["status"] == "Not Available":
            j['pdf_download'] = {
                "status": "Not Available",
                "file_name": "NA",
                "directory": "NA"
            }
            continue
        file_name = j["pdf_url"]["file_name"]
        file_path = os.path.join(DOWNLOAD_DIR, file_name)

        try:
            print(f"⬇️ Downloading {j['title']} ...")
            r = requests.get(j["pdf_url"]["url"], timeout=60, headers=headers)
            r.raise_for_status()
            with open(file_path, "wb") as f:
                f.write(r.content)
            print(f"✅ Saved: {file_path}")
            j['pdf_download'] = {
                "status": "Downloaded",
                "file_name": file_name,
                "directory": DOWNLOAD_DIR
            }
        except requests.exceptions.RequestException as e:
            print(f"⚠️ Failed to download {j['title']} - {e}")
            j['pdf_download'] = {
                "status": "Failed",
                "error": str(e),
                "file_name": "NA",
                "directory": "NA"
            }

# -------------------------------------------------
# Main Menu
# -------------------------------------------------
def main_menu():
    while True:
        print("\n=== Federal Shariat Court - Leading Judgements ===")
        print("1. Scrape and Save Leading Judgements")
        print("2. Download Judgement PDFs (from saved JSON)")
        print("3. Exit")

        choice = input("Enter your choice (1-3): ").strip()

        if choice == "1":
            judgements = scrape_leading_judgements(limit=20)
            save_to_json(judgements)
        elif choice == "2":
            if not os.path.exists(OUTPUT_JSON):
                print(f"❌ JSON file {OUTPUT_JSON} not found. Run option 1 first.")
                continue
            with open(OUTPUT_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            download_pdfs(data["judgements"])

            with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"🎉 Updated {OUTPUT_JSON} with download status.")
        elif choice == "3":
            print("👋 Exiting...")
            break
        else:
            print("⚠️ Invalid choice. Please enter 1-3.")

# -------------------------------------------------
if __name__ == "__main__":
    main_menu()
