"""Find media candidates, never treat NASA catalog membership as a license."""
import html, json, re
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen, HTTPRedirectHandler, build_opener
from pathlib import Path
UA = "DANHVERSE-CloudStudio/4.1 (https://github.com/danhxaykenh1-boop/1-KH-CH)"
HOSTS = {"commons.wikimedia.org","upload.wikimedia.org","images-api.nasa.gov","images-assets.nasa.gov"}
MAX = 120*1024*1024
def checked(url):
    u=urlparse(url)
    if u.scheme!="https" or u.hostname not in HOSTS or u.username or u.password:
        raise ValueError("Unexpected media host")
    return url
class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req,fp,code,msg,headers,checked(newurl))
def get(url, limit=4*1024*1024):
    with build_opener(Redirect()).open(Request(checked(url),headers={"User-Agent":UA}),timeout=35) as r:
        checked(r.geturl())
        data=r.read(limit+1)
        if len(data)>limit: raise ValueError("Response exceeds limit")
        return data
def api(url,params):
    return json.loads(get(url+"?"+urlencode(params)))
def plain(s):
    return html.unescape(re.sub(r"<[^>]+>","",s or "")).strip()
def commons(query, titles=None):
    params={"action":"query","format":"json","prop":"imageinfo","iiprop":"url|size|mime|extmetadata","iiextmetadatafilter":"LicenseShortName|LicenseUrl|Artist|Credit|Restrictions|Copyrighted"}
    if titles:
        params["titles"]="|".join(titles[:12])
    else:
        params.update({"generator":"search","gsrnamespace":6,"gsrsearch":"filetype:video "+query,"gsrlimit":30})
    obj=api("https://commons.wikimedia.org/w/api.php",params)
    results=[]
    for page in obj.get("query",{}).get("pages",{}).values():
        for info in page.get("imageinfo",[])[:1]:
            m=info.get("extmetadata",{})
            field=lambda k:plain(m.get(k,{}).get("value",""))
            lic=field("LicenseShortName")
            # Only unambiguously permissive categories. Never infer from missing metadata.
            if lic.lower() not in {"public domain","cc0","cc0 1.0","cc by 4.0","cc by 3.0"}: continue
            if field("Restrictions"): continue
            if not str(info.get("mime","")).startswith("video/"): continue
            if not 0<info.get("size",0)<=MAX: continue
            if lic.lower().startswith("cc by") and (not field("Artist") or not field("LicenseUrl")): continue
            results.append({"provider":"commons","id":str(page["pageid"]),"title":page["title"],"url":checked(info["url"]),"source":info.get("descriptionurl"),"license":lic,"license_url":field("LicenseUrl"),"author":field("Artist"),"credit":field("Credit"),"review_required":True})
    return results
def nasa(query):
    obj=api("https://images-api.nasa.gov/search",{"q":query,"media_type":"video","page_size":5})
    out=[]
    for item in obj.get("collection",{}).get("items",[]):
        d=(item.get("data") or [{}])[0]; nid=d.get("nasa_id")
        if nid:
            out.append({"provider":"NASA","id":nid,"title":d.get("title"),"source":"https://images.nasa.gov/details/"+nid,"credit":d.get("secondary_creator"),"description":str(d.get("description",""))[:1500],"review_required":True,"license_guidance":"https://www.nasa.gov/nasa-brand-center/images-and-media/"})
    return out
def fetch_clip(item,path):
    # NASA footage must be reviewed separately before it can be added to the renderer.
    if item["provider"]!="commons": raise ValueError("Unreviewed NASA clip")
    Path(path).write_bytes(get(item["url"],MAX))

def candidates(scene):
    """Exact titles first, then bounded, scene-specific fallback searches."""
    seen=set()
    terms=[scene["query"]]+scene.get("alternatives",[])
    if scene.get("files"):
        try:
            for x in commons("",scene["files"]):
                if x["id"] not in seen:
                    seen.add(x["id"]); yield x
        except Exception as e: print("Exact-title lookup failed:",type(e).__name__,flush=True)
    for term in dict.fromkeys(terms[:5]):
        try:
            found=commons(term)
            print("Search",term,"eligible candidates",len(found),flush=True)
            for x in found:
                if x["id"] not in seen:
                    seen.add(x["id"]); yield x
        except Exception as e: print("Search failed",term,type(e).__name__,flush=True)
