import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime
from tqdm import tqdm

def scrape_fsc_cases(limit=5):
    url = "https://www.federalshariatcourt.gov.pk/judgement.php"
    base_url = "https://www.federalshariatcourt.gov.pk/"
    
    print(f"Fetching {url} ...")
    response = requests.get(url, timeout=20)
    response.encoding = "utf-8"
    soup = BeautifulSoup(response.text, "html.parser")
    
    # Find the *main judgment table* (border=1, width=100%)
    case_table = soup.find("table", {"border": "1", "width": "100%"})
    if not case_table:
        print("❌ Case table not found!")
        return None
    
    rows = case_table.find_all("tr")
    print(f"Found {len(rows)-1} data rows (excluding header).")
    
    if len(rows) <= 1:
        print("❌ No case rows found!")
        return None
    
    # Process only first `limit` rows after header
    data_rows = rows[1:1+limit]
    
    cases = []
    for row in tqdm(data_rows, desc="Scraping Cases", unit="case"):
        cols = row.find_all("td")
        if len(cols) < 9:
            # TQDM might not print this warning correctly, but we'll keep it
            tqdm.write(f"⚠️ Skipping a row, not enough columns.")
            continue
        
        sr_no = cols[0].get_text(strip=True)
        # Fallback: if sr_no isn't a number, skip
        if not sr_no.isdigit():
            tqdm.write(f"⚠️ Skipping row with invalid Sr. No: {sr_no}")
            continue
        
        case_no = cols[1].get_text(strip=True)
        case_title = cols[2].get_text(" ", strip=True)
        subject = cols[3].get_text(strip=True) or "NA"
        author_judge = cols[4].get_text(" ", strip=True)
        judgment_date = cols[5].get_text(strip=True) or "NA"
        sections = cols[6].get_text(strip=True) or "NA"
        citations = cols[7].get_text(strip=True) or "NA"
        
        # PDF link
        pdf_link = cols[8].find("a")
        download_pdf = base_url + pdf_link["href"] if pdf_link else "NA"
        
        case_data = {
            "sr_no": int(sr_no),
            "case_no": case_no,
            "case_title": case_title,
            "subject": subject,
            "author_judge": author_judge,
            "judgment_date": judgment_date,
            "sections": sections,
            "citations": citations,
            "download_pdf": download_pdf,
            "tagline": "NA"
        }
        cases.append(case_data)
        # The print statement is replaced by the TQDM progress bar
    
    # Final JSON structure
    output = {
        "metadata": {
            "file_name": "case_summary_data.json",
            "file_type": "json",
            "total_cases": len(cases),
            "created_on": datetime.today().strftime("%Y-%m-%d"),
            "source": "Supreme Court / Federal Shariat Court Data",
            "description": "This file contains structured case summary data including case details, judges, judgment dates, citations, and downloadable case judgments."
        },
        "cases": cases
    }
    
    with open("case_summary_data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print("🎉 Scraping complete. Saved to case_summary_data.json")
    return output


if __name__ == "__main__":
    total_cases = 12530
    try:
        num_to_scrape = int(input(f"How many cases would you like to scrape? (Total: {total_cases}, Default: 5): ") or 5)
        if num_to_scrape > total_cases:
            print(f"⚠️ Number exceeds total cases. Scraping all {total_cases} cases.")
            num_to_scrape = total_cases
    except ValueError:
        print("Invalid input. Defaulting to 5 cases.")
        num_to_scrape = 5

    data = scrape_fsc_cases(limit=num_to_scrape)
    if data:
        # The final print is optional as the function already confirms completion
        pass
