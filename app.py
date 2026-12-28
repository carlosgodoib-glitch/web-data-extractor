import csv
import io
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from flask import Flask, render_template, request, send_file

app = Flask(__name__)

EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,3}\)?[\s.-]?)?\d{4,5}[\s.-]?\d{4}")


def unique(values):
    return list(dict.fromkeys(v.strip() for v in values if v and v.strip()))


def extract(url):
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    response = requests.get(
        url,
        headers={"User-Agent": "WebExtractorMVP/1.0 (respectful research tool)"},
        timeout=20,
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = " ".join(soup.stripped_strings)
    links = [urljoin(response.url, a.get("href")) for a in soup.select("a[href]")]
    return {
        "url": response.url,
        "status": response.status_code,
        "title": soup.title.get_text(" ", strip=True) if soup.title else "",
        "description": (soup.find("meta", attrs={"name": "description"}) or {}).get("content", "") if soup.find("meta", attrs={"name": "description"}) else "",
        "emails": "; ".join(unique(EMAIL_RE.findall(response.text))),
        "phones": "; ".join(unique(PHONE_RE.findall(text))),
        "links": "; ".join(unique(links)),
        "text": text[:10000],
    }


@app.route("/", methods=["GET", "POST"])
def index():
    results, errors = [], []
    if request.method == "POST":
        urls = unique(request.form.get("urls", "").replace(",", "\n").splitlines())
        for url in urls[:100]:
            try:
                results.append(extract(url))
            except Exception as exc:
                errors.append(f"{url}: {exc}")
    return render_template("index.html", results=results, errors=errors)


@app.post("/export")
def export_csv():
    rows = request.form.getlist("rows")
    output = io.StringIO()
    fields = ["url", "status", "title", "description", "emails", "phones", "links", "text"]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        values = row.split("||", len(fields) - 1)
        writer.writerow(dict(zip(fields, values)))
    data = io.BytesIO(output.getvalue().encode("utf-8-sig"))
    return send_file(data, mimetype="text/csv", as_attachment=True, download_name="resultados.csv")


if __name__ == "__main__":
    app.run(debug=True)
