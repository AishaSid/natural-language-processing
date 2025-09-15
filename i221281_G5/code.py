import requests
from bs4 import BeautifulSoup
import json
import os

# make sure PDFs folder exists
os.makedirs("PDFs_G5", exist_ok=True)

# Example: Federal Shariat Court Laws page
url = "https://www.federalshariatcourt.gov.pk/en/laws/#1520835933857-fee61cac-98af"
response = requests.get(url)
soup = BeautifulSoup(response.text, "lxml")

# find all PDF links on the page
pdf_links = [a['href'] for a in soup.find_all('a', href=True) if a['href'].endswith(".pdf")]

data = []

for link in pdf_links[:1]:  # just test with first PDF
    filename = link.split("/")[-1]
    filepath = os.path.join("PDFs_G5", filename)

    # download PDF
    pdf_response = requests.get(link)
    with open(filepath, "wb") as f:
        f.write(pdf_response.content)

    # prepare metadata
    entry = {
        "title": filename.replace(".pdf", ""),
        "url": link,
        "local_path": filepath,
    }
    data.append(entry)

# save to JSON
with open("ShariahLaw_G5.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=4, ensure_ascii=False)

print("✅ One law PDF downloaded and saved to JSON")
