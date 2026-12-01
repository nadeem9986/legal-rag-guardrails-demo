"""Scrape legaldesk.com pages into data/docs.json (uses the original scraper, 1s delay between pages).
   The scraped text is third-party content, so it is not committed to this repo.
       python scrape_corpus.py          # 10 documents (a mix of types)
       python scrape_corpus.py 25       # first 25 of the preference list + sitemap
       python scrape_corpus.py all      # every /documents/ and /affidavits/ page in the sitemap (~116, a few minutes)
   Why a sitemap: the /documents page itself only lists 3 links, so the old scraper never saw the rest.
   The site changes over time, so a later scrape may differ from the one the stored results were made with."""
import json, os, re, sys
import requests
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "before"))
from src.utils.scraper import LegalDocumentScraper

SITE = "https://legaldesk.com"
SITEMAPS = [SITE + "/page-sitemap1.xml", SITE + "/page-sitemap2.xml"]
# A mix of document types first (the original 3, then employment, loans, business, family, consumer, affidavit).
PREFERRED = [
    "documents/rental-agreement", "documents/general-power-of-attorney",
    "documents/non-disclosure-confidentiality-agreement", "documents/job-offer-and-employment-contract",
    "documents/loan-agreement", "documents/partnership-agreement", "documents/will-in-favour-of-family",
    "documents/gift-deed", "documents/consumer-complaint", "affidavits/joint-affidavit-for-registration-of-marriage",
    "documents/indemnity-agreement", "documents/promissory-note", "documents/consultancy-agreement",
    "documents/breach-of-contract-notice", "documents/leave-and-license-agreement",
]


def sitemap_urls():
    urls = []
    for sm in SITEMAPS:
        r = requests.get(sm, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        urls += re.findall(r"<loc>([^<]+)</loc>", r.text)
    keep = [u for u in urls if re.match(re.escape(SITE) + r"/(documents|affidavits)/[^/]+/?$", u)]
    return list(dict.fromkeys(keep))   # drops city sub-pages like /documents/rental-agreement/ka-bangalore


def pick(urls, n):
    have = {u.replace(SITE + "/", "").strip("/"): u for u in urls}
    chosen = [have[p] for p in PREFERRED if p in have]
    chosen += [u for u in urls if u not in chosen]
    return chosen if n is None else chosen[:n]


def title_from(url):
    return url.rstrip("/").split("/")[-1].replace("-", " ").title()


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "10"
    n = None if arg == "all" else int(arg)
    chosen = pick(sitemap_urls(), n)
    print(f"Scraping {len(chosen)} pages from the legaldesk.com sitemap...")
    scraper = LegalDocumentScraper()
    docs = []
    for i, u in enumerate(chosen, 1):
        print(f"[{i}/{len(chosen)}] ", end="")
        docs.append(scraper.scrape_document(u, title_from(u)))
    docs = [d for d in docs if d.get("content")]
    os.makedirs(os.path.join(here, "data"), exist_ok=True)
    json.dump(docs, open(os.path.join(here, "data", "docs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("saved", len(docs), "documents")
