# Tools for papers/ and chris.bib

(The leading underscore keeps this folder out of the published Jekyll site.)

## check_papers.py

Checks every entry in `papers/chris.bib` whose `url` points to
`christoph-benzmueller.de/papers/<file>.pdf`:

* the file must exist in `papers/`;
* the first pages of the PDF must contain most words of the entry's title.

```
python3 _tools/check_papers.py          # needs poppler: pdftotext, pdfinfo
```

It also rewrites `_tools/pdf-index.csv` (key, file, pages, title match, title) — the
lookup table for which file belongs to which entry.

The same check runs on GitHub for every push that touches `papers/` or `_tools/`
(`.github/workflows/check-papers.yml`).

When a link is correct although the check fails (the PDF prints the title differently,
or the link goes to a whole proceedings volume), add the key with a reason to
`check_papers_allow.txt`.

## File names do not always match the keys

Many PDFs in `papers/` were renumbered over the years, so a file name is not always the
key of the entry that links it (for example W22 links `W21.pdf`, W45 links `W40.pdf`).
The `url` field in `chris.bib` is authoritative; `pdf-index.csv` lists the pairs.
The files are deliberately not renamed: their URLs are linked from outside
(Google Scholar, ResearchGate, other pages), and GitHub Pages cannot redirect PDFs.

## Old PDFs and OCR (December 2026)

51 old PDFs (1992–2006, mostly bitmap Type 3 fonts) had no usable text. 28 were
replaced by OCR versions (`ocrmypdf`), 21 got an invisible text layer over the unchanged
pages, T1 the same, and T2 was recompiled from the original LaTeX sources
(chrisgitlab/papers/diss, final version of July 1999).
