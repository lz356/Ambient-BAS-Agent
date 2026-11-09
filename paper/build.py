"""Build the manuscript from paper/manuscript.md.

    python paper/build.py   ->  paper/manuscript.docx, paper/manuscript.pdf, paper/latex/manuscript.tex (elsarticle)

* {{Name}} placeholders are filled from paper/results_macros.tex (written by experiments/analyze.py).
* Cross references (@fig:x, @tbl:x, @sec:x) are numbered here (no pandoc-crossref needed).
* Citations use pandoc citeproc for DOCX/PDF and natbib for the LaTeX source.
"""
import re
import subprocess
import sys
from pathlib import Path

import pypandoc

PAPER = Path(__file__).resolve().parent
BUILD = PAPER / "build"
PANDOC = pypandoc.get_pandoc_path()


def macros():
    out = {}
    f = PAPER / "results_macros.tex"
    if f.exists():
        for line in f.read_text().splitlines():
            m = re.match(r"\\newcommand\{\\(\w+)\}\{(.*)\}\s*$", line)
            if m:
                out[m.group(1)] = m.group(2).replace("{,}", ",")
    return out


def expand(text, mac):
    missing = sorted({k for k in re.findall(r"\{\{(\w+)\}\}", text) if k not in mac})
    if missing:
        print("WARNING undefined macros:", missing)
    return re.sub(r"\{\{(\w+)\}\}", lambda m: mac.get(m.group(1), "??"), text)


def number_refs(text):
    """Number figures, tables and sections; replace @fig:x / @tbl:x / @sec:x with numbers."""
    labels = {}
    # sections: top-level headings with {#sec:...}
    n = 0
    for m in re.finditer(r"^# (.+?)\s*\{#(sec:[\w-]+)\}", text, flags=re.M):
        n += 1
        labels[m.group(2)] = ("Section", str(n))
    n = 0
    for m in re.finditer(r"!\[[^\]]*\]\([^)]*\)\{#(fig:[\w-]+)", text):
        n += 1
        labels[m.group(1)] = ("Fig.", str(n))
    n = 0
    for m in re.finditer(r"^: .*?\{#(tbl:[\w-]+)\}", text, flags=re.M):
        n += 1
        labels[m.group(1)] = ("Table", str(n))
    # captions get their number
    def figcap(m):
        lab = m.group(3)
        return f"![Fig. {labels[lab][1]}. {m.group(1)}]({m.group(2)}){{#{lab}"
    text = re.sub(r"!\[([^\]]*)\]\(([^)]*)\)\{#(fig:[\w-]+)", figcap, text)
    text = re.sub(r"^: (.*?)\s*\{#(tbl:[\w-]+)\}", lambda m: f": Table {labels[m.group(2)][1]}. {m.group(1)}", text, flags=re.M)
    # numbered section headings
    k = 0

    def sec(m):
        nonlocal k
        k += 1
        return f"# {k}. {m.group(1)}"
    text = re.sub(r"^# (.+?)\s*\{#sec:[\w-]+\}", sec, text, flags=re.M)
    # subsection numbering
    out, s1, s2 = [], 0, 0
    for line in text.splitlines():
        if re.match(r"^# \d+\. ", line):
            s1 = int(line[2:].split(".")[0])
            s2 = 0
        elif line.startswith("## ") and s1:
            s2 += 1
            line = f"## {s1}.{s2}. {line[3:]}"
        out.append(line)
    text = "\n".join(out)
    # references in text (also "Fig. @fig:x" -> "Fig. 1")
    def ref(m):
        lab = m.group(1)
        if lab not in labels:
            return m.group(0)
        kind, num = labels[lab]
        return f"{kind} {num}"
    text = re.sub(r"(?:Fig\.|Table|Section)\s+@((?:fig|tbl|sec):[\w-]+)", lambda m: ref(m), text)
    text = re.sub(r"@((?:fig|tbl|sec):[\w-]+)", ref, text)
    return text


def display_math_to_images(text, outdir):
    """For HTML/PDF only: render $$...$$ with matplotlib mathtext."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    outdir.mkdir(parents=True, exist_ok=True)
    i = 0

    def repl(m):
        nonlocal i
        i += 1
        tex = m.group(1).strip().replace(r"\text", r"\mathrm").replace(r"\quad", r"\ \ ")
        fig = plt.figure(figsize=(0.01, 0.01))
        fig.text(0, 0, f"${tex}$", fontsize=12)
        p = outdir / f"eq{i}.png"
        fig.savefig(p, dpi=250, bbox_inches="tight", pad_inches=0.04, transparent=True)
        plt.close(fig)
        return f'\n<p class="eq"><img src="{p.as_posix()}" style="height:1.6em"/> <span class="eqn">({i})</span></p>\n'
    return re.sub(r"\$\$(.+?)\$\$", repl, text, flags=re.S)


CSS = """
@page { size: A4; margin: 22mm 20mm 22mm 20mm; @bottom-center { content: counter(page); font-size: 9pt; color: #555; } }
html body { max-width: none !important; padding: 0 !important; margin: 0 !important; }
body { font-family: 'DejaVu Serif', Georgia, serif; font-size: 10.2pt; line-height: 1.45; color: #111; }
h1.title { font-size: 17pt; line-height: 1.25; margin: 0 0 6pt 0; }
p.author { font-size: 11pt; margin: 2pt 0; } p.date { display:none; }
h1 { font-size: 12.5pt; margin: 16pt 0 6pt 0; } h2 { font-size: 11pt; margin: 12pt 0 4pt 0; font-style: italic; }
p { text-align: justify; margin: 0 0 6pt 0; }
figure { margin: 10pt 0; text-align: center; page-break-inside: avoid; } figure img { max-width: 100%; }
figcaption { font-size: 9pt; text-align: left; color: #222; margin-top: 4pt; }
table { border-collapse: collapse; font-size: 8.3pt; margin: 8pt 0; width: 100%; page-break-inside: avoid; }
th, td { border-top: 0.5pt solid #999; border-bottom: 0.5pt solid #999; padding: 2.5pt 4pt; vertical-align: top; text-align: left; }
th { background: #f1f1ee; } caption { caption-side: top; font-size: 9pt; text-align: left; margin-bottom: 4pt; }
code { font-size: 8.5pt; } .eq { text-align: center; } .eqn { float: right; }
div.csl-entry { font-size: 8.8pt; margin-bottom: 3pt; padding-left: 1.5em; text-indent: -1.5em; }
.meta { font-size: 9.5pt; color: #333; margin-bottom: 10pt; }
"""


def header_block(text):
    m = re.match(r"---\n(.*?)\n---\n", text, flags=re.S)
    meta = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip().strip('"')
    return meta, text[m.end():]


def run(args, inp):
    p = subprocess.run([PANDOC] + args, input=inp.encode(), capture_output=True, cwd=PAPER)
    if p.returncode != 0:
        print(p.stderr.decode()[:3000])
        sys.exit(1)
    err = p.stderr.decode()
    if err.strip():
        print(err[:1500])
    return p.stdout


def main():
    BUILD.mkdir(exist_ok=True)
    src = (PAPER / "manuscript.md").read_text()
    text = number_refs(expand(src, macros()))
    meta, body = header_block(text)
    front = (f"---\ntitle: \"{meta['title']}\"\nauthor: \"{meta['author']} ({meta['affiliation']}; {meta['email']})\"\n"
             f"bibliography: references.bib\nlink-citations: true\nreference-section-title: References\n---\n\n")
    kw = f"\n**Keywords:** {meta['keywords']}\n\n"
    body = body.replace("# References {-}\n", "")
    md = front + body.replace("# Introduction", kw + "# Introduction", 1)
    (BUILD / "manuscript_expanded.md").write_text(md)
    # ---- DOCX (native equations)
    run(["-f", "markdown", "-t", "docx", "--citeproc", "-o", str(PAPER / "manuscript.docx")], md)
    # ---- HTML -> PDF
    html_md = display_math_to_images(md, BUILD / "eq")
    html = run(["-f", "markdown", "-t", "html5", "--standalone", "--citeproc", "--metadata", "lang=en"], html_md).decode()
    html = html.replace("</head>", f"<style>{CSS}</style></head>")
    (BUILD / "manuscript.html").write_text(html)
    from weasyprint import HTML
    HTML(string=html, base_url=str(PAPER)).write_pdf(PAPER / "manuscript.pdf")
    # ---- LaTeX (elsarticle) source for submission
    tex_body = run(["-f", "markdown", "-t", "latex", "--natbib"], body).decode()
    tex_body = tex_body.replace("\\section{Highlights}", "% highlights").replace("\\section*{Highlights}", "% highlights")
    abstract = re.search(r"# Abstract \{-\}\n\n(.*?)\n\n# ", body, flags=re.S).group(1)
    abs_tex = run(["-f", "markdown", "-t", "latex", "--natbib"], abstract).decode()
    tex_main = re.split(r"\\section\*?\{Introduction\}", tex_body, maxsplit=1)
    tex_main = "\\section{Introduction}" + tex_main[1] if len(tex_main) == 2 else tex_body
    hl = re.search(r"# Highlights \{-\}\n\n(.*?)\n\n# ", body, flags=re.S).group(1)
    hl_items = "\n".join("\\item " + h[2:] for h in hl.splitlines() if h.startswith("- "))
    kw_tex = meta["keywords"].replace("; ", " \\sep ")
    latex = f"""\\documentclass[preprint,12pt,authoryear]{{elsarticle}}
\\usepackage{{graphicx,amsmath,amssymb,booktabs,longtable,array,calc,hyperref,textcomp}}
\\providecommand{{\\tightlist}}{{\\setlength{{\\itemsep}}{{0pt}}\\setlength{{\\parskip}}{{0pt}}}}
\\def\\pandocbounded#1{{#1}}
\\journal{{Energy and Buildings}}
\\begin{{document}}
\\begin{{frontmatter}}
\\title{{{meta['title']}}}
\\author{{{meta['author']}\\corref{{cor1}}}}
\\ead{{{meta['email']}}}
\\cortext[cor1]{{Corresponding author}}
\\affiliation{{organization={{University of Arizona}}, city={{Tucson}}, state={{AZ}}, country={{USA}}}}
\\begin{{abstract}}
{abs_tex}
\\end{{abstract}}
\\begin{{highlights}}
{hl_items}
\\end{{highlights}}
\\begin{{keyword}}
{kw_tex}
\\end{{keyword}}
\\end{{frontmatter}}
{tex_main}
\\bibliographystyle{{elsarticle-harv}}
\\bibliography{{references}}
\\end{{document}}
"""
    latex = latex.replace("\\section*{Abstract}", "% abstract (in frontmatter)")
    latex = re.sub(r"\\section\*?\{Abstract\}.*?(?=\\section)", "", latex, flags=re.S)
    ld = PAPER / "latex"
    ld.mkdir(exist_ok=True)
    (ld / "manuscript.tex").write_text(latex)
    (ld / "references.bib").write_text((PAPER / "references.bib").read_text())
    print("built: manuscript.docx, manuscript.pdf, latex/manuscript.tex")


if __name__ == "__main__":
    main()
