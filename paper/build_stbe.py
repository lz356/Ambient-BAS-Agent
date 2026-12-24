"""Build the manuscript and the submission package for Science and Technology for the Built Environment (STBE).

    python paper/build_stbe.py

Outputs
    paper/manuscript.docx, paper/manuscript.pdf             reading copy with the author's name
    STBE submission/01_title_page_with_author_details.docx  title page with author details (separate file, double blind)
    STBE submission/02_manuscript_anonymous.docx            review file: no author, no identifying links
    STBE submission/03_figures/Figure_N.pdf, .png           figures as separate files
    STBE submission/04_supplementary_material.docx, .pdf    supplementary material (anonymous)

Journal rules applied here: abstract of 100 to 200 words, no keywords, at most 9000 words, double spacing, letter paper
with 1 in margins, no line numbers, American spelling, Taylor & Francis CSE author-date references.
"""
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import BUILD, CSS, PAPER, display_math_to_images, expand, header_block, includes, macros, run, tidy_docx  # noqa: E402

ROOT = PAPER.parent
SUB = ROOT / "STBE submission"
SRC = PAPER / "stbe_src"
REF = SUB / "for_your_reference"
CSL = "tf-cse-author-date.csl"
NAMED = {"EmuName": "EmuBAS", "EmuLink": "https://github.com/TensorBuildLab/Virtual-BAS",
         "AckText": "[Acknowledgments and funding details to be added by the author.]",
         "DataText": "The ambient LLM agent, the conventional automation layer, the scenarios with the definitions of the "
                     "unanticipated situations, the experiment and analysis scripts, and all raw results (transcripts, actions, "
                     "work orders, messages and events, including the replaced runs) are openly available at "
                     "https://github.com/lz356/Ambient-BAS-Agent. The emulator is available at "
                     "https://github.com/TensorBuildLab/Virtual-BAS."}
ANON = {"EmuName": "an open source BAS emulator", "EmuLink": "name and link omitted for review",
        "AckText": "",                      # the journal asks for this section to be left blank in the review file
        "DataText": "The ambient LLM agent, the conventional automation layer, the scenarios with the definitions of the "
                    "unanticipated situations, the experiment and analysis scripts, and all raw results (transcripts, actions, "
                    "work orders, messages and events, including the replaced runs) are openly available in a public "
                    "repository, as is the emulator. The links identify the author and are given on the title page; they "
                    "will be added here after review."}


AI_TEXT = ("Generative AI was used in this work. The author used Claude Code (Anthropic) with the models Claude Opus 5.5 and "
           "Claude Fable 5.2 to write and debug the software (the ambient agent, the conventional automation layer, the scenarios "
           "and the analysis scripts), to run the simulation experiments, to search and check the literature, and to draft and "
           "edit the text, tables and figures of this manuscript. The purpose was to complete the implementation and the large "
           "number of simulation runs in the available time and to improve the clarity of the writing. The author designed the "
           "study, directed and checked each step, reviewed and revised the code, the results and the text, verified the "
           "references, and takes full responsibility for the content. The language models GLM-5.3-Flash and Qwen3.6-27B are "
           "the object of the study and are described in the Method section.")
NAMED["AiText"] = ANON["AiText"] = AI_TEXT


# --------------------------------------------------------------------------------------------------------------------
# Reference list in the Taylor & Francis CSE-9 author-date style (guide: https://files.taylorandfrancis.com/tf_cse.pdf).
# references.bib is converted to CSL JSON and corrected here, so that the .bib file stays a plain record.
def _au(*names):
    return [{"family": n.split(",")[0].strip(), "given": n.split(",")[1].strip()} for n in names]


REF_FIXES = {   # checked against Crossref and arXiv on 2026-12-20
    "king2024sasha": {"DOI": "10.1145/3643505", "page": "1-38", "URL": None},
    "deng2023survey": {"author": _au("Deng, Yang", "Lei, Wenqiang", "Lam, Wai", "Chua, Tat-Seng"),
                       "container-title": "Proceedings of the Thirty-Second International Joint Conference on Artificial Intelligence (IJCAI-23)",
                       "page": "6583-6591", "DOI": "10.24963/ijcai.2023/738", "URL": None, "note": None, "publisher": "IJCAI"},
    "lee2025jarvis": {"author": _au("Lee, Sungmin", "Kang, Minju", "Lee, Joonhee", "Lee, Seungyong", "Kim, Dongju", "Hong, Jingi",
                                    "Shin, Jun", "Zhang, Pei", "Ko, JeongGil")},
    "jiang2026optagent": {"note": None},
    "bhatt2026thermollm": {"title": "ThermoLLM: LLM-based multi-zone HVAC control with a spatiotemporal context"},
    "katipamula2005review1": {"DOI": "10.1080/10789669.2005.10391123"},
    "kim2018fddreview": {"DOI": "10.1080/23744731.2017.1318008"},
    "weiser1991computer": {"DOI": "10.1038/scientificamerican0991-94"},
    "yan2025general": {"DOI": "10.55092/sc20250004"},
    "he2025dissertation": {"genre": "dissertation"},
    "iea2023buildings": {"type": "webpage", "publisher": "International Energy Agency", "note": "[accessed 2026 Nov 14]",
                         "URL": "https://www.iea.org/energy-system/buildings"},
    "iso7730": {"type": "book", "publisher": "International Organization for Standardization", "number": "ISO 7730:2005",
                "title": "Ergonomics of the thermal environment—analytical determination and interpretation of thermal comfort "
                         "using calculation of the PMV and PPD indices and local thermal comfort criteria"},
    "fddbarriers": {"genre": None},
    "alarmmgmt": {"container-title": "2018 ASHRAE Winter Conference", "note": None},
    "mulayim2025extraction": {"container-title": "2025 ASHRAE Annual Conference", "publisher": "ASHRAE"},
    "anon2025advancing": {"container-title": "NeurIPS 2025 Workshop on UrbanAI: Harnessing Artificial Intelligence for Smart Cities"},
    "lin2025pillm": {"container-title": "NeurIPS 2025 Workshop on UrbanAI: Harnessing Artificial Intelligence for Smart Cities"},
    "bendale2015openworld": {"container-title": "Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (CVPR)",
                             "publisher": "IEEE"},
    "brickqa": {"container-title": "Proceedings of the 13th ACM International Conference on Systems for Energy-Efficient Buildings, "
                                   "Cities, and Transportation (BuildSys ’26)"},
    "mulayim2026buildingqa": {"container-title": "Proceedings of the 12th ACM International Conference on Systems for Energy-Efficient "
                                                 "Buildings, Cities, and Transportation (BuildSys ’25)"},
    "sawada2024office": {"container-title": "Proceedings of the 11th ACM International Conference on Systems for Energy-Efficient "
                                            "Buildings, Cities, and Transportation (BuildSys ’24)"},
    "ly2025smart": {"container-title": "Companion Proceedings of the 33rd ACM International Conference on the Foundations of Software "
                                       "Engineering (FSE Companion ’25)"},
    "saleh2025llm": {"container-title": "2025 IEEE 45th International Conference on Distributed Computing Systems Workshops (ICDCSW)",
                     "publisher": "IEEE"},
    "yao2023react": {"container-title": "International Conference on Learning Representations (ICLR 2023)"},
}
KEEP_CAPS_AFTER_COLON = {"ASHRAE", "LLM", "HVAC", "AI", "ChatGPT", "BOPTEST", "ReAct"}


def make_bibliography():
    """references.bib -> references_cse.json with the corrections the CSE-9 guide asks for."""
    refs = json.loads(run(["-f", "bibtex", "-t", "csljson", "references.bib"], ""))
    out = []
    for r in refs:
        r.update({k: v for k, v in REF_FIXES.get(r["id"], {}).items()})
        for k in [k for k, v in r.items() if v is None]:
            del r[k]
        r.pop("publisher-place", None)                       # CSE-9 omits the publisher's location
        m = re.search(r"arxiv\.org/abs/([\w.]+?)(v\d+)?$", r.get("URL", ""))
        if m and r.get("type", "") in ("", "article", "manuscript"):   # preprint model
            r.update({"type": "article", "genre": "preprint", "publisher": "arXiv", "number": m.group(1),
                      "DOI": f"10.48550/arXiv.{m.group(1)}"})
            r.pop("URL", None)
        if r.get("DOI"):
            r.pop("URL", None)
        if isinstance(r.get("title"), str):                  # subtitle starts in lowercase unless it is a name
            def low(mm):
                w = mm.group(2)
                keep = w in KEEP_CAPS_AFTER_COLON or sum(c.isupper() for c in w) > 1 or any(c.isdigit() for c in w)
                return mm.group(1) + (w if keep else w[0].lower() + w[1:])
            r["title"] = re.sub(r"(: )([A-Z][\w’'-]*)", low, r["title"])
        out.append(r)
    (PAPER / "references_cse.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return {r["id"]: r for r in out}


def number_refs(text, prefix=""):
    """Number figures, tables and sections ("Figure 1", "Table 1", "Section 1"); prefix "S" for the supplement."""
    labels = {}
    for kind, pat, flags in (("Section", r"^# (?:.+?)\s*\{#(sec:[\w-]+)\}", re.M),
                             ("Figure", r"!\[[^\]]*\]\([^)]*\)\{#(fig:[\w-]+)", 0),
                             ("Table", r"^: .*?\{#(tbl:[\w-]+)\}", re.M)):
        for n, m in enumerate(re.finditer(pat, text, flags=flags), 1):
            labels[m.group(1)] = (kind, f"{prefix}{n}")
    text = re.sub(r"!\[([^\]]*)\]\(([^)]*)\)\{#(fig:[\w-]+)",
                  lambda m: f"![Figure {labels[m.group(3)][1]}. {m.group(1)}]({m.group(2)}){{#{m.group(3)}", text)
    text = re.sub(r"^: (.*?)\s*\{#(tbl:[\w-]+)\}", lambda m: f": Table {labels[m.group(2)][1]}. {m.group(1)}", text, flags=re.M)
    text = re.sub(r"^(#+ .+?)\s*\{#sec:[\w-]+\}", r"\1", text, flags=re.M)

    def ref(m):
        lab = m.group(1)
        if lab not in labels:
            print("WARNING unknown reference", lab)
            return m.group(0)
        return f"{labels[lab][0]} {labels[lab][1]}"
    text = re.sub(r"(?:Figure|Fig\.|Table|Section)\s+@((?:fig|tbl|sec):[\w-]+)", ref, text)
    return re.sub(r"@((?:fig|tbl|sec):[\w-]+)", ref, text), labels


def rebalance_tables(md):
    """Give each pipe table column a width that follows its content (pandoc takes relative widths from the dashes)."""
    lines, out, i = md.splitlines(), [], 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"^\|[-:| ]+\|$", lines[i + 1]):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            rows = [[c.strip() for c in l.strip().strip("|").split("|")] for k, l in enumerate(lines[i:j]) if k != 1]
            n = len(rows[0])
            lens = [[len(r[c]) for r in rows if c < len(r)] for c in range(n)]
            w = [min(60.0, max(6.0, 0.5 * max(L) + 0.5 * sum(L) / len(L))) for L in lens]
            dashes = [max(3, round(100 * x / sum(w))) for x in w]
            out.append(lines[i])
            out.append("|" + "|".join("-" * d for d in dashes) + "|")
            out.extend(lines[i + 2:j])
            i = j
        else:
            out.append(lines[i])
            i += 1
    return "\n".join(out) + "\n"


def prepare(src_name, extra, prefix=""):
    mac = macros()
    mac.update(extra)
    text = expand(includes((PAPER / src_name).read_text()), mac)
    text = expand(text, mac)          # macros inside included tables or inside macro texts
    text, labels = number_refs(text, prefix)
    meta, body = header_block(text)
    return meta, rebalance_tables(body), labels


def word_count(body):
    main = body.split("# Acknowledgments")[0]       # abstract and main text; the statements after the conclusions are not counted
    main = re.sub(r"<!--.*?-->", "", main, flags=re.S)
    prose = "\n".join(l for l in main.splitlines() if not l.startswith(("|", ": ", "![")))
    prose = re.sub(r"\[@[^\]]*\]|\{#[^}]*\}|\$[^$]*\$", " ", prose)
    tables = "\n".join(l for l in main.splitlines() if l.startswith(("|", ": ", "![")))
    tables = re.sub(r"\([^)]*\.png\)|\{#[^}]*\}|[-|]+", " ", tables)
    w = lambda s: len(re.findall(r"[A-Za-z0-9][A-Za-z0-9.,%’'°]*", s))  # noqa: E731
    ab = re.search(r"# Abstract \{-\}\n\n(.*?)\n\n# ", main, flags=re.S).group(1)
    return {"abstract": w(ab), "text": w(prose) - w(ab), "tables_and_captions": w(tables)}


def style_docx(path, double=True, anonymous=False, tables_pt=8, page_numbers=False):
    """Letter paper, 1 in margins, Times New Roman 12 pt, double spacing; title 16 pt and author block left aligned
    (author's own formatting edits); heading levels bold / bold italic / italic."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor
    tidy_docx(path)
    d = Document(path)
    for s in d.sections:
        s.page_width, s.page_height = Inches(8.5), Inches(11)
        s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(1)
    black = RGBColor(0, 0, 0)

    def font(st, size, bold=None, italic=None):
        st.font.name = "Times New Roman"
        rpr = st.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = rpr.makeelement(qn("w:rFonts"), {})
            rpr.append(rf)
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rf.set(qn(a), "Times New Roman")
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
            if rf.get(qn(a)) is not None:
                del rf.attrib[qn(a)]
        st.font.size = Pt(size)
        st.font.color.rgb = black
        if bold is not None:
            st.font.bold = bold
        if italic is not None:
            st.font.italic = italic
    names = {s.name: s for s in d.styles}
    for n in ("Normal", "Body Text", "First Paragraph", "Compact", "Bibliography", "Block Text", "Abstract"):
        if n in names:
            font(names[n], 12)
            if double and n != "Compact":
                names[n].paragraph_format.line_spacing = 2.0
            names[n].paragraph_format.space_after = Pt(6 if not double else 0)
    for n, size, b, i in (("Title", 16, True, False), ("Author", 12, False, False), ("Heading 1", 12, True, False),
                          ("Heading 2", 12, True, True), ("Heading 3", 12, False, True), ("Image Caption", 11, False, False),
                          ("Table Caption", 11, False, False), ("Caption", 11, False, False)):
        if n in names:
            font(names[n], size, b, i)
            names[n].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if n.startswith("Heading"):
                names[n].paragraph_format.space_before = Pt(12)
                names[n].paragraph_format.space_after = Pt(6)
    for p in d.paragraphs:
        if p.style.name in ("Title", "Author"):
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            for r in p.runs:
                r.font.size = Pt(16 if p.style.name == "Title" else 12)
    for t in d.tables:                      # tables stay single spaced and compact
        for row in t.rows:
            for cell in row.cells:
                for par in cell.paragraphs:
                    par.paragraph_format.line_spacing = 1.0
                    for r in par.runs:
                        r.font.size = Pt(tables_pt)
                        r.font.name = "Times New Roman"
    if page_numbers:                        # centered page number in the footer (no other header or footer text)
        from docx.oxml import OxmlElement
        for s in d.sections:
            par = s.footer.paragraphs[0] if s.footer.paragraphs else s.footer.add_paragraph()
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
                r = par.add_run()
                if kind:
                    fc = OxmlElement("w:fldChar")
                    fc.set(qn("w:fldCharType"), kind)
                    r._r.append(fc)
                else:
                    it = OxmlElement("w:instrText")
                    it.set(qn("xml:space"), "preserve")
                    it.text = txt
                    r._r.append(it)
                r.font.name = "Times New Roman"
                r.font.size = Pt(12)
    cp = d.core_properties
    cp.author = "" if anonymous else cp.author
    cp.last_modified_by = ""
    cp.comments = ""
    if anonymous:
        cp.title = ""
    d.save(path)


def to_docx(md, out, **kw):
    run(["-f", "markdown", "-t", "docx", "--citeproc", "-o", str(out)], md)
    style_docx(out, **kw)


def to_pdf(md, out, name):
    html_md = display_math_to_images(md, BUILD / "eq")
    html = run(["-f", "markdown", "-t", "html5", "--standalone", "--citeproc", "--metadata", "lang=en"], html_md).decode()
    css = CSS + "\nh1.title { text-align: left; font-size: 16pt; } p.author { text-align: left; } p { text-align: left; } body, p, td, th, figcaption, caption { hyphens: none; }\n"
    html = html.replace("</head>", f"<style>{css}</style></head>")
    (BUILD / f"{name}.html").write_text(html)
    from weasyprint import HTML
    HTML(string=html, base_url=str(PAPER)).write_pdf(out)


def yaml_front(title, author=None):
    abbr = PAPER / "journal_abbreviations.json"
    y = f"---\ntitle: \"{title}\"\n" + (f"author: \"{author}\"\n" if author else "")
    y += f"bibliography: references_cse.json\ncsl: {CSL}\nlink-citations: false\n"
    if abbr.exists():
        y += f"citation-abbreviations: {abbr.name}\n"
    return y + "---\n\n"


def main():
    BUILD.mkdir(exist_ok=True)
    make_bibliography()
    (SUB / "03_figures").mkdir(parents=True, exist_ok=True)
    # ---------------------------------------------------------------- reading copy with names
    meta, body, labels = prepare("manuscript.md", NAMED)
    wc = word_count(body)
    affs = [a.strip() for a in meta["affiliation"].split(";")]
    front = yaml_front(meta["title"], meta["author"])
    front += "".join(f"{a}\\\n" for a in affs) + f"Corresponding author: {meta['email']}\n\n"
    md = front + body
    (BUILD / "manuscript_expanded.md").write_text(md)
    to_docx(md, PAPER / "manuscript.docx", double=False)
    to_pdf(md, PAPER / "manuscript.pdf", "manuscript")
    # ---------------------------------------------------------------- anonymous review file
    meta_a, body_a, _ = prepare("manuscript.md", ANON)
    for bad in ("lz356", "TensorBuildLab", "Liang", "Zhang L", "arizona.edu", "EmuBAS"):
        if bad in body_a.split("# References")[0]:
            print("WARNING identifying text in the anonymous body:", bad)
    md_a = yaml_front(meta["title"]) + f"Word count: {wc['text'] + wc['abstract']} (abstract and main text)\n\n" + body_a
    (BUILD / "manuscript_anonymous_expanded.md").write_text(md_a)
    to_docx(md_a, SUB / "02_manuscript_anonymous.docx", double=True, anonymous=True, page_numbers=True)
    # ---------------------------------------------------------------- title page
    tp = PAPER / "title_page.md"
    if tp.exists():
        mac = macros()
        mac.update(NAMED)
        mac.update({"Title": meta["title"], "WordCount": str(wc["text"] + wc["abstract"]), "WordsAbstract": str(wc["abstract"]),
                    "WordsText": str(wc["text"]), "WordsTables": str(wc["tables_and_captions"]),
                    "NFig": str(sum(1 for k, _ in labels.values() if k == "Figure")),
                    "NTab": str(sum(1 for k, _ in labels.values() if k == "Table"))})
        t = expand((tp).read_text(), mac)
        run(["-f", "markdown", "-t", "docx", "-o", str(SUB / "01_title_page_with_author_details.docx")], t)
        style_docx(SUB / "01_title_page_with_author_details.docx", double=True)
    # ---------------------------------------------------------------- figures as separate files
    figs = sorted(((int(n), lab) for lab, (k, n) in labels.items() if k == "Figure"))
    src = {m.group(2): m.group(1) for m in re.finditer(r"!\[[^\]]*\]\(([^)]*)\)\{#(fig:[\w-]+)", (PAPER / "manuscript.md").read_text())}
    for old in (SUB / "03_figures").glob("Figure*"):
        old.unlink()
    import fitz
    from PIL import Image
    for n, lab in figs:
        pdf = (PAPER / src[lab]).with_suffix(".pdf")
        shutil.copy(pdf, SUB / "03_figures" / f"Figure {n}.pdf")
        pix = fitz.open(pdf)[0].get_pixmap(dpi=600, alpha=False)
        Image.frombytes("RGB", (pix.width, pix.height), pix.samples).save(
            SUB / "03_figures" / f"Figure {n}.tif", compression="tiff_lzw", dpi=(600, 600))
    # ---------------------------------------------------------------- supplementary material
    sm = PAPER / "supplementary.md"
    if sm.exists():
        meta_s, body_s, _ = prepare("supplementary.md", ANON, prefix="S")
        md_s = yaml_front(meta_s["title"]) + body_s
        to_docx(md_s, SUB / "04_supplementary_material_anonymous.docx", double=False, anonymous=True, page_numbers=True)
        to_pdf(md_s, SUB / "04_supplementary_material_anonymous.pdf", "supplementary")
    # ---------------------------------------------------------------- cover letter, checklist, response to comments
    mac = macros()
    mac.update(NAMED)
    n_q = len(list((ROOT / "results/v2").glob("seed*/*/cas_copilot_qwen/result.json")))
    mac.update({"Title": meta["title"], "WordCount": str(wc["text"] + wc["abstract"]), "WordsAbstract": str(wc["abstract"]),
                "WordsText": str(wc["text"]), "WordsTables": str(wc["tables_and_captions"]),
                "WordsAll": f"{round((wc['text'] + wc['abstract'] + wc['tables_and_captions']) / 100) * 100:,}",
                "NFig": str(sum(1 for k, _ in labels.values() if k == "Figure")),
                "NTab": str(sum(1 for k, _ in labels.values() if k == "Table")),
                "QwenStatus": ("All 27 runs are finished and reported in the paper." if n_q >= 27 else
                               f"{n_q} of 27 runs are finished. The nine weeks with unanticipated situations are complete "
                               "and reported; the routine weeks are still running, and the sentence that will report them "
                               "is marked in the text.")})
    src = SRC
    REF.mkdir(parents=True, exist_ok=True)
    if (src / "cover_letter.md").exists():
        run(["-f", "markdown", "-t", "docx", "-o", str(SUB / "05_cover_letter.docx")], expand((src / "cover_letter.md").read_text(), mac))
        style_docx(SUB / "05_cover_letter.docx", double=False)
    if (src / "README_submission.md").exists():
        rd = expand((src / "README_submission.md").read_text(), mac)
        run(["-f", "markdown", "-t", "docx", "-o", str(SUB / "00_READ_ME_FIRST_submission_checklist.docx")], rd)
        style_docx(SUB / "00_READ_ME_FIRST_submission_checklist.docx", double=False, tables_pt=10)
    if (src / "response_to_comments.md").exists():
        run(["-f", "markdown", "-t", "docx", "-o", str(PAPER / "response_to_comments.docx")],
            expand((src / "response_to_comments.md").read_text(), mac))
        style_docx(PAPER / "response_to_comments.docx", double=False, tables_pt=10)
    for f in ("manuscript.docx", "manuscript.pdf", "response_to_comments.docx"):      # copies for the author, not for upload
        if (PAPER / f).exists():
            shutil.copy(PAPER / f, REF / {"manuscript.docx": "manuscript_with_author_names.docx",
                                          "manuscript.pdf": "manuscript_with_author_names.pdf"}.get(f, f))
    (BUILD / "word_count.json").write_text(json.dumps(wc))
    print("word count:", wc, "total", wc["text"] + wc["abstract"])
    print("built: manuscript.docx/.pdf and", SUB)


if __name__ == "__main__":
    main()
