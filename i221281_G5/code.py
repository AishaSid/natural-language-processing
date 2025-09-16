import os
import requests
import urllib3
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import json
from datetime import date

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

def get_pdf_info(soup, sections):
    pdf_info_dict = {}
    for category, div_id in sections.items():
        container = soup.find("div", {"id": div_id})
        if not container:
            print(f"Could not find section: {category}")
            continue
        
        pdf_info = []
        links = container.find_all("a", href=True)
        for a in links:
            href = a.get("href", "")
            if href.lower().endswith(".pdf"):
                url = urljoin(BASE_PAGE, href)
                title = a.get_text(strip=True)
                if not title:
                    title = os.path.splitext(os.path.basename(href))[0].replace("_", " ")
                pdf_info.append({"url": url, "title": title})
        
        pdf_info_dict[category] = pdf_info
    return pdf_info_dict

def download_and_generate_json(pdf_info_dict, out_dir, use_original_names, roll_no="i221281", download_files=True):
    os.makedirs(out_dir, exist_ok=True)
    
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

    category_map = {
        "Rules_Code": "rules_codes",
        "Acts_Ordinance": "acts_ordinances",
        "Orders_Instructions": "orders_instructions"
    }

    for category, pdf_infos in pdf_info_dict.items():
        print(f"\n{category} → found {len(pdf_infos)} PDFs")
        json_key = category_map.get(category)
        if not json_key:
            continue

        for idx, pdf_info in enumerate(pdf_infos):
            link = pdf_info["url"]
            title = pdf_info["title"]
            
            filename = os.path.basename(link) if use_original_names else f"{category}_{idx+1}.pdf"
            filepath = os.path.join(out_dir, filename)

            if download_files:
                try:
                    r = requests.get(link, verify=False, timeout=30)
                    with open(filepath, "wb") as f:
                        f.write(r.content)
                    print(f"✅ Downloaded {filename}")
                    file_path_to_save = filepath
                except Exception as e:
                    print(f"Failed to download or process {filename}: {e}")
                    file_path_to_save = link  # fallback to URL if download fails
            else:
                file_path_to_save = link  # just use the URL if not downloading

            entry = {
                "sr_no": len(data[json_key]) + 1,
                "title": title,
                "download_pdf": file_path_to_save,
                "tagline": "NA"
            }
            data[json_key].append(entry)

    # update metadata counts
    data["metadata"]["total_rules_codes"] = len(data["rules_codes"])
    data["metadata"]["total_acts_ordinances"] = len(data["acts_ordinances"])
    data["metadata"]["total_orders_instructions"] = len(data["orders_instructions"])

    # save JSON file
    output_file = f"ShariahLaw_{roll_no}.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    print(f"\n✅ JSON file created: {output_file}")
    if download_files:
        print("Done! All PDFs downloaded and JSON file generated in", out_dir)
    else:
        print("Done! JSON file generated with PDF URLs (no files downloaded).")


def task1():
    html = fetch_page(BASE_PAGE)
    soup = BeautifulSoup(html, "lxml")
    pdf_info_dict = get_pdf_info(soup, SECTIONS)
    download_choice = input("Do you want to download files? (y/n): ").strip().lower()
    name_choice = input("Save files with original names? (y for original / n for categorized): ").strip().lower()
    use_original_names = name_choice == 'y'
    download_files = download_choice == 'y'
    download_and_generate_json(pdf_info_dict, OUT_DIR, use_original_names, download_files=download_files)

def task2():
    print("Task 2 not implemented yet.")

def main_menu():
    print("Select a task:")
    print("1. Task 1 (Download PDFs and Generate JSON)")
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
