# Assignment – NLP Data Curation (Group 5)

## Tools Used

### Mentioned in requirements.txt
- Python 3.10
- requests, BeautifulSoup4
- urljoin , urllib

## Steps Followed for Laws 
1. Scraped laws from Federal Shariat Court website
2. Separately Downloaded PDFs into PDFs_i221281 folder and stored location into JSON file 
3. Extracted metadata and text
4. Saved data into JSON file (ShariahLaw_i221281.json)

### Issues Faced

- Internet issue, taking alot of time for pdfs to download  -> added a separate option to skip downloading files 

-  some pdfs take alot of time to download 

- the actual Pdf name != the link pdf name, tried exracting title from pdf itself, failed miserably 


## Steps Followed for Cases 
1. Scraped fresh html from Federal Shariat Court website
2. Stored the html into a separate file 
3. extracted all columns of table
4. Prompts user to extract how many cases 
5. extracts required information from the .html file 
6. stored data in ShariahJudgements_i221281.json

### Issues Faces 

- takes alot of time to parse the html 
- there's alot of <tr> tags, making the extraction very slow 
- there's 12530 cases, the html fetching takes time, then it doesn't take much time 

## Steps Followed for Judgements 
1. The page is similar to Reporting judgements 
2. directly fetches data from website  -> follwing the <tr> tags and all the columns
3. stored the data in a .json file 
4. uses the pfd_url from the .json file to download PDFs  
5. updates the .json file with the download_pdf sections 

### Issues Faced 

- setting/merging this code with the previous code 
- the .json file was not given for this task ( incorrect file )
- merging the files/ folders 


# Major Issues 

-> The websites themselves are slow 
-> the PDfs are too large 
-> confuses the user whether its stuck in a loop ( not scraping data) or the internet is slow 