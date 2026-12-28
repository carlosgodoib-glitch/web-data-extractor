import csv, io, re
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
from flask import Flask, jsonify, render_template, request, send_file

app = Flask(__name__)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"
EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,3}\)?[\s.-]?)?\d{4,5}[\s.-]?\d{4}")
class SiteBlocked(Exception): pass
def get_html(url):
    if not url.startswith(("http://", "https://")): url = "https://" + url
    s=requests.Session(); s.mount("https://", HTTPAdapter(max_retries=Retry(total=2, backoff_factor=.6,status_forcelist=[429,500,502,503,504],allowed_methods=["GET"])))
    r=s.get(url,headers={"User-Agent":UA,"Accept":"text/html,application/xhtml+xml","Accept-Language":"pt-BR,pt;q=0.9,en;q=0.8"},timeout=25)
    if r.status_code==403: raise SiteBlocked("Este site recusou a coleta automática (HTTP 403). Use uma API autorizada ou uma fonte que permita coleta.")
    r.raise_for_status(); return r.url,r.text
def clean(v): return " ".join((v or "").split())
def extract(url, fields=None):
    final_url,html=get_html(url); soup=BeautifulSoup(html,"html.parser")
    for tag in soup(["script","style","noscript"]): tag.decompose()
    base={"url":final_url,"title":clean(soup.title.get_text()) if soup.title else ""}; selections=[]
    for field in fields or []:
        vals=[]
        for node in soup.select(field["selector"]):
            value=node.get(field["kind"],"") if field["kind"]!="text" else node.get_text(" "); value=clean(value)
            if value and value not in vals: vals.append(value)
        selections.append((field["name"],vals))
    count=max([len(v) for _,v in selections]+[1]); rows=[]
    for i in range(count):
        row=dict(base)
        for name,vals in selections: row[name]=vals[i] if i<len(vals) else ""
        if not selections:
            text=clean(soup.get_text(" ")); row.update({"emails":"; ".join(dict.fromkeys(EMAIL_RE.findall(html))),"phones":"; ".join(dict.fromkeys(PHONE_RE.findall(text))),"text":text[:10000]})
        rows.append(row)
    return rows
@app.get("/")
def index(): return render_template("index.html")
@app.get("/preview")
def preview():
    try:
        url,html=get_html(request.args["url"]); soup=BeautifulSoup(html,"html.parser"); base=soup.new_tag("base",href=url)
        if soup.head: soup.head.insert(0,base)
        script=soup.new_tag("script"); script.string="""document.addEventListener('click',function(e){if(!window.parent.__capture)return;e.preventDefault();e.stopPropagation();let n=e.target;while(n&&n!==document.body&&!n.innerText.trim())n=n.parentElement;if(n){let cls=String(n.className||'').split(' ').filter(Boolean).join('.');window.parent.postMessage({type:'capture',text:n.innerText.trim().slice(0,500),selector:n.id?'#'+n.id:n.tagName.toLowerCase()+(cls?'.'+cls:'')},'*')}},true);"""
        (soup.body or soup).append(script); return str(soup),200,{"Content-Type":"text/html; charset=utf-8"}
    except SiteBlocked as e: return f"<h2>Site bloqueou a coleta</h2><p>{e}</p>",403
    except Exception as e: return f"<h2>Não foi possível abrir a página</h2><p>{e}</p>",400
@app.post("/extract")
def run_extract():
    data=request.get_json(force=True); url=data["url"]; fields=data.get("fields",[]); pages=max(1,min(int(data.get("pages",1)),50)); rows=[]; errors=[]
    for page in range(1,pages+1):
        try: rows.extend(extract(url.replace("{page}",str(page)),fields))
        except SiteBlocked as e: errors.append(f"{url}: {e}")
        except Exception as e: errors.append(f"{url}: falha ao acessar a página ({e})")
    return jsonify({"rows":rows,"errors":errors})
@app.post("/export")
def export():
    rows=request.get_json(force=True); fields=list(rows[0]) if rows else []; out=io.StringIO(); w=csv.DictWriter(out,fieldnames=fields); w.writeheader(); w.writerows(rows); return send_file(io.BytesIO(out.getvalue().encode("utf-8-sig")),mimetype="text/csv",as_attachment=True,download_name="extracao.csv")
if __name__=="__main__": app.run(debug=True)
