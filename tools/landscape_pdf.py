#!/usr/bin/env python3
"""Landscape PDF of a fixed-layout book (Executive Class): one page per EPUB page, same shape as the EPUB.
Usage: python3 tools/landscape_pdf.py <unpacked-epub-folder> <out.pdf>     (needs google-chrome and pikepdf)"""
import os, re, subprocess, sys, tempfile, threading, functools, http.server, html
import pikepdf

def main(src, out):
    root = os.path.join(src, "OEBPS"); opf = open(root + "/content.opf", encoding="utf-8").read()
    items = {re.search(r'\bid="([^"]+)"', m)[1]: re.search(r'href="([^"]+)"', m)[1] for m in re.findall(r"<item\b[^>]*>", opf)}
    pages = [items[i] for i in re.findall(r'<itemref\b[^>]*idref="([^"]+)"', opf)]
    body = []
    for h in pages:
        t = open(os.path.join(root, h), encoding="utf-8").read()
        b = re.search(r"<body[^>]*>(.*)</body>", t, re.S)[1]
        body.append('<section>' + b.replace("../", "") + "</section>")
    css = open(root + "/style.css", encoding="utf-8").read().split("body > :last-child")[0]
    doc = ('<!DOCTYPE html><html lang="en-CA"><head><meta charset="utf-8"><title>Executive Class</title><style>' + css +
           "@page{size:1280px 720px;margin:0}section{width:1280px;height:720px;overflow:hidden;break-after:page;position:relative}"
           "section:last-child{break-after:auto}svg{width:1280px!important;height:720px!important}</style></head><body>" + "\n".join(body) + "</body></html>")
    tmp = os.path.join(root, "_all.html"); open(tmp, "w", encoding="utf-8").write(doc)
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root); H.log_message = lambda *a: None
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
    raw = tempfile.mktemp(suffix=".pdf")
    subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer", "--timeout=300000",
                    "--print-to-pdf=" + raw, f"http://127.0.0.1:{s.server_port}/_all.html"], stderr=subprocess.DEVNULL, check=True)
    s.shutdown(); os.remove(tmp)
    with pikepdf.open(raw) as p:
        assert len(p.pages) == len(pages), (len(p.pages), len(pages))
        nav = open(root + "/nav.xhtml", encoding="utf-8").read(); toc = re.search(r'<nav[^>]*epub:type="toc".*?</nav>', nav, re.S)[0]
        num = {h: n for n, h in enumerate(pages)}
        with p.open_outline() as o:
            for h, tx in re.findall(r'<a[^>]*href="([^"#]+)[^"]*"[^>]*>(.*?)</a>', toc, re.S):
                if h in num: o.root.append(pikepdf.OutlineItem(html.unescape(re.sub(r"<[^>]+>", "", tx)).strip(), num[h]))
        p.Root.OpenAction = pikepdf.Array([p.pages[0].obj, pikepdf.Name.Fit])
        with p.open_metadata() as m: m["dc:title"] = "Executive Class"; m["dc:creator"] = ["Ron Taylor"]; m["dc:language"] = ["en-CA"]
        p.docinfo["/Title"] = "Executive Class"; p.docinfo["/Author"] = "Ron Taylor"
        p.save(out, object_stream_mode=pikepdf.ObjectStreamMode.generate, compress_streams=True)
    print("OK", out, len(pages), "landscape pages")

if __name__ == "__main__":
    main(*sys.argv[1:3])
