import io,re
from bs4 import BeautifulSoup
from flask import Flask,jsonify,render_template,request,send_file
from openpyxl import Workbook
app=Flask(__name__)
EMAIL=re.compile(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}')
PHONE=re.compile(r'(?:\(?\d{2,3}\)?[\s.-]?)?\d{4,5}[\s.-]?\d{4}')
def clean(x): return ' '.join((x or '').split())
def extract_html(source):
 s=BeautifulSoup(source,'html.parser')
 for t in s(['script','style','noscript']): t.decompose()
 title=clean(s.title.get_text()) if s.title else ''; blocks=[]
 for n in s.find_all(['article','li','section','div']):
  text=clean(n.get_text(' ')); h=n.find(['h1','h2','h3','h4','h5','strong']); ph=list(dict.fromkeys(PHONE.findall(text))); em=list(dict.fromkeys(EMAIL.findall(str(n))))
  if h and (ph or em) and 10<=len(text)<=2500 and not any(x.find(n) is not None for x in blocks): blocks.append(n)
 rows=[]
 for n in blocks:
  h=n.find(['h1','h2','h3','h4','h5','strong']); text=clean(n.get_text(' '))
  def prop(p):
   x=n.find(attrs={'itemprop':p}); return clean(x.get_text()) if x else ''
  rows.append({'Nome':clean(h.get_text()),'Telefone':'; '.join(dict.fromkeys(PHONE.findall(text))),'E-mail':'; '.join(dict.fromkeys(EMAIL.findall(str(n)))),'Endereço':prop('streetAddress'),'Município':prop('addressLocality'),'Estado':prop('addressRegion'),'CEP':prop('postalCode'),'Texto completo':text,'Título da página':title})
 return rows
@app.get('/')
def index(): return render_template('index.html')
@app.post('/extract-html')
def extract(): return jsonify({'rows':extract_html(request.get_json(force=True).get('html',''))})
@app.post('/export-xlsx')
def export():
 rows=request.get_json(force=True); wb=Workbook(); ws=wb.active; ws.title='Dados extraídos'
 if rows:
  heads=list(rows[0]); ws.append(heads)
  for r in rows: ws.append([r.get(h,'') for h in heads])
  ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
  for col in ws.columns: ws.column_dimensions[col[0].column_letter].width=min(max(max(len(str(x.value or '')) for x in col)+2,12),60)
 out=io.BytesIO(); wb.save(out); out.seek(0)
 return send_file(out,as_attachment=True,download_name='extracao.xlsx',mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
if __name__=='__main__': app.run(debug=True)
