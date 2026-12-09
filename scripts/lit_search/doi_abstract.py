"""Print OpenAlex metadata and abstract for DOIs. Usage: python scripts/lit_search/doi_abstract.py DOI [DOI ...]"""
import sys, json, urllib.request, urllib.parse
for doi in sys.argv[1:]:
    try:
        w=json.load(urllib.request.urlopen("https://api.openalex.org/works/doi:"+urllib.parse.quote(doi),timeout=60))
    except Exception as e:
        print("##",doi,"ERR",e); continue
    au=[a["author"]["display_name"] for a in w.get("authorships",[])]
    src=((w.get("primary_location") or {}).get("source") or {}).get("display_name")
    print(f'## {w["title"]}\n   {w["publication_year"]} | {src} | {doi} | {w["type"]} | cit={w["cited_by_count"]} | {w["id"].split("/")[-1]}\n   AU: {", ".join(au[:12])}{" ..." if len(au)>12 else ""}')
    inv=w.get("abstract_inverted_index")
    if inv:
        pos=sorted((p,k) for k,v in inv.items() for p in v); print("   ABS:"," ".join(k for p,k in pos))
    else: print("   ABS: (none in OpenAlex)")
