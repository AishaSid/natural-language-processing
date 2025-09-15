import os
import requests
import urllib3
from bs4 import BeautifulSoup
from urllib.parse import urljoin

# disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_PAGE = "https://www.federalshariatcourt.gov.pk/en/laws/"
OUT_DIR = "PDFs_i221281"
os.makedirs(OUT_DIR, exist_ok=True)

# fetch page (with SSL fallback)
try:
    response = requests.get(BASE_PAGE, verify=True, timeout=20)
except requests.exceptions.SSLError:
    print("⚠️   SSL verify failed, retrying with verify=False...")
    response = requests.get(BASE_PAGE, verify=False, timeout=20)

soup = BeautifulSoup(response.text, "lxml")

# tab ids from the HTML
sections = {
    "Rules_Code": "1520835933857-fee61cac-98af",
    "Acts_Ordinance": "1520835933931-8e11499e-021b",
    "Orders_Instructions": "1520913478001-20e6c342-9e5f",
}

for category, div_id in sections.items():
    container = soup.find("div", {"id": div_id})
    if not container:
        print(f"Could not find section: {category}")
        continue

    pdf_links = [urljoin(BASE_PAGE, a["href"]) for a in container.find_all("a", href=True) if a["href"].lower().endswith(".pdf")]

    print(f"\n{category} → found {len(pdf_links)} PDFs")
    for link in pdf_links:
        filename = os.path.basename(link)
        #filename = f"{category}_{idx}.pdf"
        filepath = os.path.join(OUT_DIR, filename)

        try:
            r = requests.get(link, verify=False, timeout=30)
            with open(filepath, "wb") as f:
                f.write(r.content)
            print(f"✅ Downloaded {filename}")
        except Exception as e:
            print(f"Failed {filename}: {e}")

print("\n🎉 Done! All PDFs saved in", OUT_DIR)
