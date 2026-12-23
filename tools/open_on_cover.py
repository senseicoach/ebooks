#!/usr/bin/env python3
"""Make a book open on its cover.
  EPUB folder: cover markers and start markers (guide + landmarks) all point to the first page.
  PDF file:    asks the reader to open at page 1, and tidies the title of the first bookmark.
Usage: python3 tools/open_on_cover.py <unpacked-epub-folder> | <file.pdf>
"""
import os, posixpath, re, sys

BOOKMARKS = {"Hours to a Winning Interview": "52 Hours to a Winning Interview", "BlueOcean": "Blue Ocean",
             "Breaking theEnglish Code": "Breaking the English Code", "Shadowsin the Cave": "Shadows in the Cave",
             "AN EXECUTIVE CLASS SERIES": "The Canadian Networking Code", "WHY YOU": "Why You? The Art of the Interview"}

def pdf(f):
    import pikepdf
    with pikepdf.open(f, allow_overwriting_input=True) as p:
        p.Root.OpenAction = pikepdf.Array([p.pages[0].obj, pikepdf.Name.Fit])
        with p.open_outline() as o:
            if o.root and str(o.root[0].title) in BOOKMARKS:
                o.root[0].title = BOOKMARKS[str(o.root[0].title)]
        p.save(f)
    print("PDF opens on page 1:", os.path.basename(f))

def epub(d):
    rd = lambda p: open(p, encoding="utf-8", newline="").read()
    c = rd(d + "/META-INF/container.xml")
    op = os.path.join(d, re.search(r'full-path="([^"]+)"', c)[1]); base = os.path.dirname(op)
    t = rd(op); att = lambda s: dict(re.findall(r'([\w:-]+)="([^"]*)"', s))
    items = {a["id"]: a for a in (att(m) for m in re.findall(r"<item\b[^>]*>", t))}
    first = items[att(re.findall(r"<itemref\b[^>]*>", t)[0])["idref"]]["href"]
    title = "Capa" if re.search(r"<dc:language[^>]*>\s*pt", t) else "Cover"
    start = "Início" if title == "Capa" else "Start"
    # guide
    g = re.search(r"<guide\b[^>]*>(.*?)</guide>", t, re.S)
    keep = [r for r in re.findall(r"<reference\b[^>]*?/?>(?:</reference>)?", g[1])
            if att(r).get("type") not in ("cover", "text")] if g else []
    new = "<guide>\n" + "".join("    %s\n" % r for r in [
        '<reference type="cover" title="%s" href="%s"/>' % (title, first),
        '<reference type="text" title="%s" href="%s"/>' % (start, first)] + keep) + "  </guide>"
    t = t.replace(g[0], new) if g else re.sub(r"(</spine>)", lambda m: m[0] + "\n  " + new, t, count=1)
    open(op, "w", encoding="utf-8", newline="").write(t)
    # landmarks
    navh = next(a["href"] for a in items.values() if "nav" in a.get("properties", "").split())
    np = os.path.join(base, navh); n = rd(np)
    rel = posixpath.relpath(first, posixpath.dirname(navh) or ".")
    li = '<li><a epub:type="cover" href="%s">%s</a></li>\n<li><a epub:type="bodymatter" href="%s">%s</a></li>\n' % (rel, title, rel, start)
    m = re.search(r'(<nav\b[^>]*landmarks[^>]*>.*?<ol\b[^>]*>)(.*?)(</ol>)', n, re.S)
    if m:
        body = re.sub(r'\s*<li\b[^>]*>\s*<a\b[^>]*epub:type="(?:cover|bodymatter)"[^>]*>.*?</a>\s*</li>', "", m[2], flags=re.S)
        n = n.replace(m[0], m[1] + "\n" + li + body.lstrip() + m[3])
    else:
        n = n.replace("</body>", '<nav epub:type="landmarks" id="landmarks" hidden="hidden"><ol>\n' + li + "</ol></nav>\n</body>")
    open(np, "w", encoding="utf-8", newline="").write(n)
    # pages that carry their own start marker
    for r, _, fs in os.walk(d):
        for f in fs:
            if f.endswith(("html", "htm")) and re.search(r'<body\b[^>]*epub:type="[^"]*bodymatter', rd(os.path.join(r, f))):
                print("  page start marker still in", f)
    print("EPUB opens on", first, ":", os.path.basename(d))

if __name__ == "__main__":
    for a in sys.argv[1:]:
        (pdf if a.endswith(".pdf") else epub)(a)
