#!/usr/bin/env python3
"""Check that the local PDFs linked from papers/chris.bib exist and match their entries.

For every entry whose `url` points to christoph-benzmueller.de/papers/<file>.pdf:
  * the file must exist in papers/                                    (error)
  * the PDF's first pages must contain most words of the entry's title (error)
Entries listed in _tools/check_papers_allow.txt are reported but not counted as errors
(e.g. a link to a whole proceedings volume, or a cover sheet without the title).

Also writes _tools/pdf-index.csv: key, file, pages, title match, title.

Needs poppler (pdftotext, pdfinfo).  Usage:  python3 _tools/check_papers.py [--quiet]
Exit status 1 if there are errors.
"""
import csv, os, re, subprocess, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIB = os.path.join(ROOT, 'papers', 'chris.bib')
ALLOW = os.path.join(ROOT, '_tools', 'check_papers_allow.txt')
INDEX = os.path.join(ROOT, '_tools', 'pdf-index.csv')
URL_RE = re.compile(r'christoph-benzmueller\.de/papers/([^/{}\s]+\.pdf)\s*$', re.I)
THRESHOLD = 0.75


def norm(s):
    s = re.sub(r'\\["\'`^~]\{?(\w)\}?', r'\1', s)      # LaTeX accents: {\"o} -> o
    s = s.replace('ﬁ', 'fi').replace('ﬂ', 'fl').replace('ß', 'ss')
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r'\\[a-zA-Z]+', ' ', s)                   # remaining LaTeX commands
    return re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()


def braced(text, i):
    """Return the content of the {...} group starting at text[i] == '{' and its end."""
    depth = 0
    for j in range(i, len(text)):
        depth += text[j] == '{'
        depth -= text[j] == '}'
        if depth == 0:
            return text[i + 1:j], j
    return text[i + 1:], len(text)


def entries(bib):
    for m in re.finditer(r'@(\w+)\s*\{\s*([^,\s]+)\s*,', bib):
        if m.group(1).lower() in ('string', 'comment', 'preamble'):
            continue
        body, _ = braced(bib, bib.index('{', m.start()))
        fields = {}
        for f in re.finditer(r'(?m)^\s*([A-Za-z_]+)\s*=\s*\{', body):
            fields.setdefault(f.group(1).lower(), braced(body, f.end() - 1)[0])
        yield m.group(2), fields


def pdf_text(path):
    r = subprocess.run(['pdftotext', '-l', '4', path, '-'], capture_output=True, text=True, errors='ignore')
    return norm(r.stdout)[:8000]


def pdf_pages(path):
    r = subprocess.run(['pdfinfo', path], capture_output=True, text=True, errors='ignore')
    m = re.search(r'Pages:\s+(\d+)', r.stdout)
    return int(m.group(1)) if m else 0


def title_match(title, text):
    words = [w for w in norm(title).split() if len(w) > 3]
    if not words:
        return 1.0
    # old Type3/OCR text sometimes drops an 's' (font encoding) -- accept that variant too
    hit = sum(w in text or w.replace('s', ' ') in text for w in words)
    return hit / len(words)


def main():
    quiet = '--quiet' in sys.argv
    allow = set()
    if os.path.exists(ALLOW):
        for line in open(ALLOW, encoding='utf-8'):
            line = line.split('#', 1)[0].strip()
            if line:
                allow.add(line.split()[0])
    bib = open(BIB, encoding='utf-8').read()
    rows, errors, allowed = [], [], []
    for key, f in entries(bib):
        m = URL_RE.search(re.sub(r'\s+', ' ', f.get('url', '')).strip())
        if not m:
            continue
        fname = m.group(1)
        path = os.path.join(ROOT, 'papers', fname)
        title = re.sub(r'\s+', ' ', f.get('title', '')).replace('{', '').replace('}', '')
        if not os.path.exists(path):
            problem = f'{key}: linked file papers/{fname} does not exist'
            (allowed if key in allow else errors).append(problem)
            rows.append([key, fname, '', 'missing', title])
            continue
        score = title_match(title, pdf_text(path))
        rows.append([key, fname, pdf_pages(path), f'{score:.2f}', title])
        if score < THRESHOLD:
            problem = f'{key}: papers/{fname} does not look like "{title[:70]}" (title match {score:.2f})'
            (allowed if key in allow else errors).append(problem)

    rows.sort(key=lambda r: (re.sub(r'\d.*', '', r[0]), int(re.search(r'\d+', r[0]).group()) if re.search(r'\d+', r[0]) else 0, r[0]))
    with open(INDEX, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['key', 'file', 'pages', 'title_match', 'title'])
        w.writerows(rows)

    if not quiet:
        print(f'{len(rows)} entries link a local PDF; index written to _tools/pdf-index.csv')
        for p in allowed:
            print('  allowed:', p)
    for p in errors:
        print('ERROR:', p)
    if errors:
        print(f'{len(errors)} problem(s). Fix the url field or the file; if the link is intended, '
              f'add the key with a reason to _tools/check_papers_allow.txt')
        return 1
    if not quiet:
        print('OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
