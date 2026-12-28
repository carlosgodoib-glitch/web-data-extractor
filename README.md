# Web Data Extractor — MVP

Aplicação Flask para PythonAnywhere que extrai título, descrição, texto, links, e-mails e telefones de páginas HTML e permite exportar CSV.

## Instalação local

```bash
pip install -r requirements.txt
python app.py
```

Acesse `http://127.0.0.1:5000`.

## Publicação no PythonAnywhere

1. Envie esta pasta para o PythonAnywhere.
2. No Bash Console, execute `pip3.10 install --user -r requirements.txt`.
3. Em Web, crie uma aplicação Flask/manual e use o arquivo WSGI apontando para esta pasta:

```python
import sys
sys.path.insert(0, '/home/SEU_USUARIO/web_extractor')
from app import app as application
```

4. Clique em Reload.
