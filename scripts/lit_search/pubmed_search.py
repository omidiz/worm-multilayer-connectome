"""Search PubMed via NCBI E-utilities. Usage: python scripts/lit_search/pubmed_search.py "query" [N]"""
import sys, json, urllib.request, urllib.parse, time
q=sys.argv[1]; n=int(sys.argv[2]) if len(sys.argv)>2 else 40
u="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?"+urllib.parse.urlencode({"db":"pubmed","term":q,"retmax":n,"retmode":"json","sort":"relevance"})
d=json.load(urllib.request.urlopen(u,timeout=60)); ids=d["esearchresult"]["idlist"]
print("# total",d["esearchresult"]["count"])
if not ids: sys.exit()
time.sleep(0.4)
u="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?"+urllib.parse.urlencode({"db":"pubmed","id":",".join(ids),"retmode":"json"})
s=json.load(urllib.request.urlopen(u,timeout=60))["result"]
for i in ids:
    r=s[i]; doi=[a["value"] for a in r.get("articleids",[]) if a["idtype"]=="doi"]
    au=r.get("authors",[]); 
    print(f'- [{r.get("pubdate","")[:4]}] {r["title"]} | {au[0]["name"] if au else ""}..{r.get("lastauthor","")} | {r.get("source")} | {doi[0] if doi else ""} | PMID {i}')
