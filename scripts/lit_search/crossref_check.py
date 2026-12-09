"""Print Crossref metadata (title, first/last author, year, venue, type) for DOIs.

Usage: python scripts/lit_search/crossref_check.py DOI [DOI ...]
Used to check that citations in notes/lit_review.md match the registered metadata.
"""
import json
import sys
import urllib.parse
import urllib.request

for doi in sys.argv[1:]:
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi)
    try:
        m = json.load(urllib.request.urlopen(url, timeout=60))["message"]
    except Exception as e:  # report and continue; never invent metadata
        print(f"{doi}\tERROR\t{e}")
        continue
    au = m.get("author", [])
    first = au[0].get("family", "?") if au else "?"
    last = au[-1].get("family", "?") if au else "?"
    year = (m.get("issued", {}).get("date-parts") or [[None]])[0][0]
    venue = (m.get("container-title") or [m.get("institution", [{}])[0].get("name", "") if m.get("institution") else ""])[0]
    title = " ".join((m.get("title") or ["?"])[0].split())
    print(f"{doi}\t{year}\t{m.get('type')}\t{venue}\t{first} .. {last} (n={len(au)})\t{title}")
