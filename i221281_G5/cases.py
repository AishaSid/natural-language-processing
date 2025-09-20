import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime
import os

HTML_FILE = "judgements_page.html"
JSON_FILE = "ShariahJudgements_i221281.json"
BASE_URL = "https://www.federalshariatcourt.gov.pk/"

# -------------------------------------------------
# Save HTML from website
# -------------------------------------------------
def save_html():
    url = BASE_URL + "judgement.php"
    print(f"Fetching {url} ...")
    response = requests.get(url, timeout=30)
    response.encoding = "utf-8"
    
    with open(HTML_FILE, "w", encoding="utf-8") as f:
        f.write(response.text)
    
    print(f"Saved HTML to {HTML_FILE}")

# -------------------------------------------------
# Parse HTML into JSON
# -------------------------------------------------
def parse_html_to_json(limit=5):
    if not os.path.exists(HTML_FILE):
        print(f"HTML file {HTML_FILE} not found. Please download it first.")
        return
    
    with open(HTML_FILE, "r", encoding="utf-8") as f:
        html = f.read()
    
    soup = BeautifulSoup(html, "lxml")
    
    case_table = soup.find("table", {"border": "1", "width": "100%"})
    if not case_table:
        print("Could not find case table in HTML.")
        return
    
    rows = case_table.find_all("tr")
    cases = []
    count = 0
    
    for row in rows[1:]:  # skip header
        cols = row.find_all("td")
        if len(cols) < 9:
            continue
        
        sr_no = cols[0].get_text(strip=True)
        if not sr_no.isdigit():
            continue
        
        case_no = cols[1].get_text(strip=True)
        case_title = cols[2].get_text(" ", strip=True)
        subject = cols[3].get_text(strip=True) or "NA"
        author_judge = cols[4].get_text(" ", strip=True)
        judgment_date = cols[5].get_text(strip=True) or "NA"
        sections = cols[6].get_text(strip=True) or "NA"
        citations = cols[7].get_text(strip=True) or "NA"
        
        pdf_link = cols[8].find("a")
        pdf_url = BASE_URL + pdf_link["href"] if pdf_link else "NA"
        
        cases.append({
            "sr_no": int(sr_no),
            "case_no": case_no,
            "case_title": case_title,
            "subject": subject,
            "author_judge": author_judge,
            "judgment_date": judgment_date,
            "sections": sections,
            "citations": citations,
            "pdf_url": pdf_url,
            "download_pdf": {
                "directory": "NA",
                "file_name": "NA"
            },
            "tagline": "NA"
        })
        
        count += 1
        print(f"Scraped case {sr_no}: {case_no}")
        if count >= limit:
            break
    
    output = {
        "metadata": {
            "file_name": JSON_FILE,
            "file_type": "json",
            "total_cases": len(cases),
            "created_on": datetime.today().strftime("%Y-%m-%d"),
            "source": "Supreme Court / Federal Shariat Court Data",
            "description": "This file contains structured case summary data including case details, judges, judgment dates, citations, and downloadable case judgments."
        },
        "cases": cases
    }
    
    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"Saved {len(cases)} cases to {JSON_FILE}")

# -------------------------------------------------
# Download PDFs from JSON
# -------------------------------------------------
def download_pdfs_from_json():
    if not os.path.exists(JSON_FILE):
        print(f"JSON file {JSON_FILE} not found. Please create it first.")
        return

    with open(JSON_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    cases = data.get("cases", [])
    if not cases:
        print("No cases found in JSON file.")
        return

    pdf_dir = "PDFs_i221281/ReportingJudgements"
    os.makedirs(pdf_dir, exist_ok=True)

    for case in cases:
        pdf_url = case.get("pdf_url")
        if not pdf_url or pdf_url == "NA":
            continue  # skip invalid URLs

        try:
            # Build file name
            file_name = os.path.basename(pdf_url.strip())
            if not file_name.lower().endswith(".pdf") or not file_name:
                case_no = case.get("case_no", "unknown").replace("/", "_")
                file_name = f"{case_no}.pdf"

            file_path = os.path.join(pdf_dir, file_name)

            # If file already exists, skip download but update JSON
            if os.path.exists(file_path):
                print(f"⏩ Skipped (already exists): {file_name}")
                case.setdefault("download_pdf", {})
                case["download_pdf"]["directory"] = pdf_dir
                case["download_pdf"]["file_name"] = file_name
                continue

            # Download fresh
            response = requests.get(pdf_url, timeout=20)
            response.raise_for_status()

            if not response.content or len(response.content) < 500:  # broken file
                print(f"⚠️ Skipping invalid PDF: {pdf_url}")
                continue

            with open(file_path, "wb") as f:
                f.write(response.content)

            print(f"✅ Downloaded {file_name}")

            # Update JSON
            case.setdefault("download_pdf", {})
            case["download_pdf"]["directory"] = pdf_dir
            case["download_pdf"]["file_name"] = file_name

        except requests.exceptions.RequestException as e:
            print(f"❌ Error downloading {pdf_url}: {e}")
        except Exception as e:
            print(f"❌ Unexpected error for {pdf_url}: {e}")

    # Save JSON updates
    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print("✨ Updated JSON with PDF download information.")
# -------------------------------------------------
# Combined option
# -------------------------------------------------
def download_and_parse(limit=5):
    save_html()
    parse_html_to_json(limit=limit)

# -------------------------------------------------
# Menu
# -------------------------------------------------
def main_menu():
    while True:
        print("\n=== Federal Shariat Court Scraper ===")
        print("1. Download HTML from website")
        print("2. Parse saved HTML to JSON")
        print("3. Download & Parse (fresh)")
        print("4. Download PDFs from JSON")
        print("5. Exit")
        
        choice = input("Enter your choice (1-5): ").strip()
        
        if choice == "1":
            save_html()
        elif choice == "2":
            limit = input("Enter number of cases to scrape (default 5): ").strip()
            limit = int(limit) if limit.isdigit() else 5
            parse_html_to_json(limit=limit)
        elif choice == "3":
            limit = input("Enter number of cases to scrape (default 5): ").strip()
            limit = int(limit) if limit.isdigit() else 5
            download_and_parse(limit=limit)
        elif choice == "4":
            download_pdfs_from_json()
        elif choice == "5":
            print("Exiting...")
            break
        else:
            print("Invalid choice. Please enter 1-5.")

# -------------------------------------------------
if __name__ == "__main__":
    main_menu()
