import os
import requests
import urllib3
from bs4 import BeautifulSoup
from urllib.parse import urljoin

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

def task1():
    html = fetch_page(BASE_PAGE)
    soup = BeautifulSoup(html, "lxml")
    pdf_dict = get_pdf_links(soup, SECTIONS)
    download_choice = input("Do you want to download files? (y/n): ").strip().lower()
    if download_choice == 'y':
        name_choice = input("Save files with original names? (y for original / n for categorized): ").strip().lower()
        use_original_names = name_choice == 'y'
        download_pdfs(pdf_dict, OUT_DIR, use_original_names)
    else:
        print("Skipping download.")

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
