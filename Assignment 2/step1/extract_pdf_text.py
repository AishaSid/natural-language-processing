from pathlib import Path
import sys

pdf_path = Path('Assignment 2 – Vectors & Language Modeling.pdf')
if not pdf_path.exists():
    print('PDF not found:', pdf_path)
    sys.exit(2)

try:
    import PyPDF2
except Exception as e:
    print('PyPDF2 not available:', e)
    sys.exit(3)

reader = PyPDF2.PdfReader(str(pdf_path))
full = []
for i, page in enumerate(reader.pages, start=1):
    text = ''
    try:
        text = page.extract_text() or ''
    except Exception:
        text = ''
    if text:
        # Print page number and a snippet if it mentions OCR or clean
        low = text.lower()
        if 'ocr' in low or 'clean' in low or 'cleaning' in low or 'preprocess' in low or 'token' in low:
            print(f'--- PAGE {i} ---')
            # print lines containing the keywords
            for line in text.splitlines():
                l = line.strip()
                if not l:
                    continue
                ll = l.lower()
                if 'ocr' in ll or 'clean' in ll or 'cleaning' in ll or 'preprocess' in ll or 'token' in ll:
                    print(line)
            print('\n')
        full.append(text)

# If nothing printed, write first 2 pages to a text file for manual inspection
if not any(['ocr' in p.lower() or 'clean' in p.lower() for p in full]):
    out = Path('assignment_text_preview.txt')
    out.write_text('\n\n'.join(full[:5]), encoding='utf-8')
    print('No explicit OCR/cleaning keywords found; wrote first 5 pages to', out)
else:
    print('Search complete.')
