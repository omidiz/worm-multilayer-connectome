"""Search OpenAlex (covers journals, bioRxiv, arXiv). Usage:
    python scripts/lit_search/openalex_search.py "query" [--filter F] [--n N] [--abs]
    python scripts/lit_search/openalex_search.py --filter cites:W2514803758 --n 200   # forward citations
"""
import sys, json, urllib.request, urllib.parse, argparse
ap=argparse.ArgumentParser()
ap.add_argument("q",nargs="?")
ap.add_argument("--filter",default="")
ap.add_argument("--n",type=int,default=25)
ap.add_argument("--abs",action="store_true")
ap.add_argument("--sort",default="")
ap.add_argument("--page",type=int,default=1)
a=ap.parse_args()
params={"per_page":a.n,"page":a.page}
if a.q: params["search"]=a.q
if a.filter: params["filter"]=a.filter
if a.sort: params["sort"]=a.sort
url="https://api.openalex.org/works?"+urllib.parse.urlencode(params)
d=json.load(urllib.request.urlopen(url,timeout=60))
print("# total",d["meta"]["count"])
for w in d["results"]:
    src=(w.get("primary_location") or {}).get("source") or {}
    au=w.get("authorships",[])
    first=au[0]["author"]["display_name"] if au else "?"
    last=au[-1]["author"]["display_name"] if au else "?"
    print(f'- [{w["publication_year"]}] {w["title"]} | {first}..{last} | {src.get("display_name")} | {w.get("doi")} | cit={w["cited_by_count"]} | {w["id"].split("/")[-1]}')
    if a.abs and w.get("abstract_inverted_index"):
        inv=w["abstract_inverted_index"]; pos=[]
        for k,v in inv.items():
            for p in v: pos.append((p,k))
        print("    ABS:", " ".join(k for p,k in sorted(pos))[:1500])
