import io, re
from bs4 import BeautifulSoup
from flask import Flask, jsonify, render_template, request, send_file
from openpyxl import Workbook
app=Flask(__name__)
def clean(v): return ' '.join((v or '').split())
def extract_html(source):
    soup=BeautifulSoup(source or '', 'html.parser')
    for tag in soup(['script','style','noscript']): tag.decompose()
    people=soup.find_all(attrs={'itemscope':True,'itemtype':re.compile(r'Person$')})
    rows=[]
    for node in people:
        def prop(name):
            item=node.find(attrs={'itemprop':name}); return clean(item.get_text(' ')) if item else ''
        given,family=prop('givenName'),prop('familyName'); heading=node.find(['h1','h2','h3','h4','h5','strong'])
        name=clean(' '.join(x for x in (given,family) if x)) or (clean(heading.get_text()) if heading else '')
        phone=prop('telephone')
        if not phone:
            tel=node.find('a',href=re.compile(r'^tel:')); phone=clean(tel.get_text(' ')) if tel else ''
        rows.append({'Nome':name,'Telefone':phone,'Município':prop('addressLocality'),'Estado':prop('addressRegion'),'Endereço':prop('streetAddress')})
    return rows
@app.get('/')
def index(): return render_template('index.html')
@app.post('/extract-html')
def extract(): return jsonify({'rows':extract_html(request.get_json(force=True).get('html',''))})
@app.post('/export-xlsx')
def export():
    rows=request.get_json(force=True) or []; wb=Workbook(); ws=wb.active; ws.title='Dados extraídos'; heads=['Nome','Telefone','Município','Estado','Endereço']; ws.append(heads)
    for row in rows: ws.append([row.get(h,'') for h in heads])
    ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
    out=io.BytesIO(); wb.save(out); out.seek(0)
    return send_file(out,as_attachment=True,download_name='extracao.xlsx',mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
if __name__=='__main__': app.run(debug=True)
