import os
import requests
import urllib3
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import json
from datetime import date
from PyPDF2 import PdfReader

# disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_PAGE = "https://www.federalshariatcourt.gov.pk/en/laws/"
OUT_DIR = "PDFs_i221281"
SECTIONS = {
    "Rules_Code": "1520835933857-fee61cac-98af",
    "Acts_Ordinance": "1520835933931-8e11499e-021b",
    "Orders_Instructions": "1520913478001-20e6c342-9e5f",
}

def fetch_page(url):
    try:
        response = requests.get(url, verify=True, timeout=20)
    except requests.exceptions.SSLError:
        print("⚠️   SSL verify failed, retrying with verify=False...")
        response = requests.get(url, verify=False, timeout=20)
    return response.text

def get_pdf_links(soup, sections):
    pdf_dict = {}
    for category, div_id in sections.items():
        container = soup.find("div", {"id": div_id})
        if not container:
            print(f"Could not find section: {category}")
            continue
        pdf_links = [urljoin(BASE_PAGE, a["href"]) for a in container.find_all("a", href=True) if a["href"].lower().endswith(".pdf")]
        pdf_dict[category] = pdf_links
    return pdf_dict

def download_pdfs(pdf_dict, out_dir, use_original_names):
    os.makedirs(out_dir, exist_ok=True)
    for category, links in pdf_dict.items():
        print(f"\n{category} → found {len(links)} PDFs")
        for idx, link in enumerate(links):
            filename = os.path.basename(link) if use_original_names else f"{category}_{idx+1}.pdf"
            filepath = os.path.join(out_dir, filename)
            try:
                r = requests.get(link, verify=False, timeout=30)
                with open(filepath, "wb") as f:
                    f.write(r.content)
                print(f"✅ Downloaded {filename}")
            except Exception as e:
                print(f"Failed {filename}: {e}")
    print("\nDone! All PDFs saved in", out_dir)


def make_shariah_law_json(out_dir, roll_no="i221281"):
    data = {
        "metadata": {
            "file_name": f"ShariahLaw_{roll_no}.json",
            "file_type": "json",
            "total_rules_codes": 0,
            "total_acts_ordinances": 0,
            "total_orders_instructions": 0,
            "created_on": str(date.today()),
            "source": "Federal Shariat Court of Pakistan",
            "description": "This file contains structured metadata about Rules & Codes, Acts/Ordinances, and Orders/Instructions relevant to Shariah law, linked with their downloadable PDF documents."
        },
        "rules_codes": [],
        "acts_ordinances": [],
        "orders_instructions": []
    }

    # loop through files in the download folder
    for filename in sorted(os.listdir(out_dir)):
        if not filename.lower().endswith(".pdf"):
            continue

        filepath = os.path.join(out_dir, filename)
        # Extract title from inside the PDF
        try:
            reader = PdfReader(filepath)
            first_page = reader.pages[0]
            text = first_page.extract_text()
            title = text.strip().split('\n')[0] if text else os.path.splitext(filename)[0].replace("_", " ")
        except Exception as e:
            print(f"Could not extract title from {filename}: {e}")
            title = os.path.splitext(filename)[0].replace("_", " ")

        entry = {
            "sr_no": None,
            "title": title,
            "download_pdf": f"{out_dir}/{filename}",
            "tagline": "NA"
        }

        if filename.startswith("Rules_Code"):
            data["rules_codes"].append(entry)
        elif filename.startswith("Acts_Ordinance"):
            data["acts_ordinances"].append(entry)
        elif filename.startswith("Orders_Instructions"):
            data["orders_instructions"].append(entry)

    # add serial numbers and counts
    for cat in ["rules_codes", "acts_ordinances", "orders_instructions"]:
        for idx, entry in enumerate(data[cat], start=1):
            entry["sr_no"] = idx

    total_rules_codes = len(data["rules_codes"])
    total_acts_ordinances = len(data["acts_ordinances"])
    total_orders_instructions = len(data["orders_instructions"])


    data["metadata"]["total_rules_codes"] = total_rules_codes
    data["metadata"]["total_acts_ordinances"] = total_acts_ordinances
    data["metadata"]["total_orders_instructions"] = total_orders_instructions

    # save JSON file
    output_file = f"ShariahLaw_{roll_no}.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    print(f"✅ JSON file created: {output_file}")



def task1():
    download_choice = input("Do you want to download files? (y/n): ").strip().lower()
    if download_choice == 'y':
        html = fetch_page(BASE_PAGE)
        soup = BeautifulSoup(html, "lxml")
        pdf_dict = get_pdf_links(soup, SECTIONS)
        name_choice = input("Save files with original names? (y for original / n for categorized): ").strip().lower()
        use_original_names = name_choice == 'y'
        download_pdfs(pdf_dict, OUT_DIR, use_original_names)
    else:
        print("Skipping download.")
    make_shariah_law_json(OUT_DIR, roll_no="i221281")

def task2():
    print("Task 2 not implemented yet.")

def main_menu():
    print("Select a task:")
    print("1. Task 1 (PDF Download & Categorization)")
    print("2. Task 2")
    choice = input("Enter 1 or 2: ").strip()
    if choice == '1':
        task1()
    elif choice == '2':
        task2()
    else:
        print("Invalid choice.")

if __name__ == "__main__":
    main_menu()
