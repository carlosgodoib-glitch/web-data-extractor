import io, re
from bs4 import BeautifulSoup
from flask import Flask, jsonify, render_template, request, send_file
from openpyxl import Workbook
app = Flask(__name__)
PHONE = re.compile(r'(?:\(?\d{2,3}\)?[\s.-]?)?\d{4,5}[\s.-]?\d{4}')
EMAIL = re.compile(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}')
def clean(v): return ' '.join((v or '').split())
def extract_html(source):
    soup=BeautifulSoup(source or '', 'html.parser'); title=clean(soup.title.get_text()) if soup.title else ''
    for tag in soup(['script','style','noscript']): tag.decompose()
    people=soup.find_all(attrs={'itemscope':True,'itemtype':re.compile(r'Person$')})
    if not people: people=[n for n in soup.find_all(['article','li','section','div']) if n.find(['h1','h2','h3','h4','h5','strong']) and (PHONE.search(n.get_text(' ')) or EMAIL.search(str(n)))]
    rows=[]
    for node in people:
        def prop(name):
            item=node.find(attrs={'itemprop':name}); return clean(item.get_text(' ')) if item else ''
        given,family=prop('givenName'),prop('familyName'); heading=node.find(['h1','h2','h3','h4','h5','strong'])
        name=clean(' '.join(x for x in (given,family) if x)) or (clean(heading.get_text()) if heading else '')
        text=clean(node.get_text(' '))
        rows.append({'Nome':name,'Telefone':'; '.join(dict.fromkeys(PHONE.findall(text))),'E-mail':'; '.join(dict.fromkeys(EMAIL.findall(str(node)))),'Endereço':prop('streetAddress'),'Município':prop('addressLocality'),'Estado':prop('addressRegion'),'CEP':prop('postalCode'),'Texto completo':text,'Título da página':title})
    return rows
@app.get('/')
def index(): return render_template('index.html')
@app.post('/extract-html')
def extract(): return jsonify({'rows':extract_html(request.get_json(force=True).get('html',''))})
@app.post('/export-xlsx')
def export():
    rows=request.get_json(force=True) or []; wb=Workbook(); ws=wb.active; ws.title='Dados extraídos'
    if rows:
        heads=list(rows[0]); ws.append(heads)
        for row in rows: ws.append([row.get(h,'') for h in heads])
        ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
    out=io.BytesIO(); wb.save(out); out.seek(0)
    return send_file(out,as_attachment=True,download_name='extracao.xlsx',mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
if __name__=='__main__': app.run(debug=True)
