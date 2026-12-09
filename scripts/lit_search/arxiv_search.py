"""Search the arXiv API. Usage: python scripts/lit_search/arxiv_search.py 'abs:elegans AND abs:neuropeptide'"""
import sys, urllib.request, urllib.parse, re, xml.etree.ElementTree as ET
q=sys.argv[1]
u="http://export.arxiv.org/api/query?"+urllib.parse.urlencode({"search_query":q,"max_results":30,"sortBy":"relevance"})
t=ET.parse(urllib.request.urlopen(u,timeout=60)); ns={"a":"http://www.w3.org/2005/Atom"}
for e in t.getroot().findall("a:entry",ns):
    au=[a.find("a:name",ns).text for a in e.findall("a:author",ns)]
    print(f'- [{e.find("a:published",ns).text[:4]}] {" ".join(e.find("a:title",ns).text.split())} | {au[0]}..{au[-1]} | {e.find("a:id",ns).text}')
