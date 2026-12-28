import csv,io,re,requests
from bs4 import BeautifulSoup
from flask import Flask,jsonify,render_template,request,send_file
app=Flask(__name__); E=re.compile(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}'); P=re.compile(r'(?:\(?\d{2,3}\)?[\s.-]?)?\d{4,5}[\s.-]?\d{4}')
def clean(x):return ' '.join((x or '').split())
def get(url):
 r=requests.get(url,headers={'User-Agent':'Mozilla/5.0'},timeout=25); r.raise_for_status(); return r.url,r.text
def extract(url,fields):
 final,html=get(url); s=BeautifulSoup(html,'html.parser')
 for t in s(['script','style','noscript']):t.decompose()
 title=clean(s.title.get_text()) if s.title else ''
 if not fields:
  out=[]
  for n in s.find_all(['article','li','section','div']):
   raw=clean(n.get_text(' ')); h=n.find(['h1','h2','h3','h4','h5','strong']); ph=list(dict.fromkeys(P.findall(raw))); em=list(dict.fromkeys(E.findall(str(n))))
   if h and (ph or em) and len(raw)<=2500 and not any(x.find(n) is not None for x in out):out.append(n)
  rows=[]
  for n in out:
   h=n.find(['h1','h2','h3','h4','h5','strong']); raw=clean(n.get_text(' ')); rows.append({'nome':clean(h.get_text()),'telefone':'; '.join(dict.fromkeys(P.findall(raw))),'email':'; '.join(dict.fromkeys(E.findall(str(n)))),'texto':raw,'title':title,'url':final})
  if rows:return rows
 vals=[]
 for f in fields:
  a=[clean(x.get(f.get('kind','text'),'') if f.get('kind')!='text' else x.get_text(' ')) for x in s.select(f['selector'])]; vals.append((f['name'],[x for x in dict.fromkeys(a) if x]))
 return [{**{'url':final,'title':title},**{k:(v[i] if i<len(v) else '') for k,v in vals}} for i in range(max([len(v) for _,v in vals]+[1]))]
@app.get('/')
def index():return render_template('index.html')
@app.get('/preview')
def preview():
 try:
  u,h=get(request.args['url']); return h
 except Exception as e:return f'<h2>Não foi possível abrir</h2><p>{e}</p>',400
@app.post('/extract')
def run():
 d=request.get_json(force=True); rows=[]; errs=[]
 for i in range(max(1,min(int(d.get('pages',1)),50))):
  try:rows+=extract(d['url'].replace('{page}',str(i+1)),d.get('fields',[]))
  except Exception as e:errs.append(str(e))
 return jsonify({'rows':rows,'errors':errs})
@app.post('/export')
def export():
 rows=request.get_json(force=True); o=io.StringIO(); w=csv.DictWriter(o,fieldnames=list(rows[0]) if rows else []); w.writeheader(); w.writerows(rows); return send_file(io.BytesIO(o.getvalue().encode('utf-8-sig')),mimetype='text/csv',as_attachment=True,download_name='extracao.csv')
