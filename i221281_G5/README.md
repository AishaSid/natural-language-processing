# Assignment – NLP Data Curation (Group 5)

## Tools Used
- Python 3.10
- requests, BeautifulSoup4, Selenium
- PyPDF2 / pdfplumber for PDF parsing
- pandas for data handling

## Steps Followed
1. Scraped laws from Federal Shariat Court website
2. Downloaded PDFs into PDFs_G5 folder
3. Extracted metadata and text
4. Saved data into JSON files (ShariahLaw_G5.json, ShariahJudgements_G5.json)

## Issues Faced
- Some PDFs were scanned, required OCR (Tesseract)
- Website structure required Selenium for dynamic content
