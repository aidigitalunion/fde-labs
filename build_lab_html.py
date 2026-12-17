"""Builds the website version of the labs from the README files.

  pip install markdown
  python build_lab_html.py                 # writes ../Lab html/
  python build_lab_html.py --out docs      # writes docs/ for GitHub Pages

Edit a lab's README.md or lab_info.py, run this again, and upload the folder to your website.
Change BRAND / TAGLINE below to match your site.
"""
from __future__ import annotations

import html
import re
import shutil
from pathlib import Path

import markdown

from lab_info import LAB_INFO, MERMAID_CLASSES

BRAND = "Digital Union AI Academy · FDE Labs"
REPO_URL = "https://github.com/aidigitalunion/fde-labs"   # change to your GitHub repository, then rebuild
TAGLINE = "16 practical labs for Forward Deployed Engineers — open-source tools, synthetic data, step-by-step guidance."
H = Path(__file__).resolve().parent
OUT = H.parent / "Lab html"   # override: python build_lab_html.py --out docs

BLURB = {
    1: "Decode the FDE role and analyse a public-sector RFP with an LLM: explicit needs, hidden needs and your own skill gaps.",
    2: "Mine 800 telecom tickets for process bottlenecks, extract interview insights and triangulate them into AI opportunities.",
    3: "Score 12 insurance AI use cases, build a roadmap in Streamlit and write a business case where code does the maths.",
    4: "Benchmark local models on KYC document extraction, build a model router and record the architecture in an ADR.",
    5: "Build a field-service copilot API with structured outputs, code-enforced safety escalation, tests and CI.",
    6: "Build a clinical-guideline RAG assistant with access control, version filtering, hybrid search and refusal, then evaluate it.",
    7: "Expose an ERP as MCP tools and build an invoice-exception agent with approval gates and prompt-injection defence.",
    8: "Lead UAT for a logistics assistant: risk-based test cases, defect log, go/no-go, fixes and regression.",
    9: "Benchmark an AML triage agent against rules and prompt versions with risk-weighted metrics and release gates.",
    10: "Build layered guardrails for a patient assistant, red-team it, and balance attack success against false refusals.",
    11: "Take an SOP assistant to production: tests, quality gate, Docker, Kubernetes, OpenTofu, CI/CD and rollback.",
    12: "Instrument an agent with OpenTelemetry, define AI SLOs and run a live incident drill with a hidden fault.",
    13: "Design human-agent autonomy levels, a safety review step, and analyse adoption with DuckDB to build a change plan.",
    14: "Measure an AI pilot properly with difference-in-differences and turn it into NPV, ROI and a CFO dashboard.",
    15: "Capstone: build, evaluate and extend a supply-chain exception agent with tools, playbook, approvals and UI.",
    16: "Executive readout, live demo with pre-flight, executive Q&A drill and the final FDE competency assessment.",
}
JOURNEY = {1: "Mission brief and your skill gaps", 2: "Discovery report and opportunities", 3: "Ranked portfolio and business case",
           4: "Model benchmark, architecture, ADRs", 5: "Working AI app with tests and CI", 6: "Grounded RAG with access control",
           7: "Agent with MCP tools and approvals", 8: "UAT evidence and go/no-go", 9: "Evaluation pipeline and release gates",
           10: "Guardrails and red-team report", 11: "CI/CD pipeline and rollback", 12: "Observability, SLOs, runbook",
           13: "Human-agent workflow and adoption plan", 14: "Measured value and CFO dashboard", 15: "Capstone agent, end to end",
           16: "Executive readout and assessment"}
CALLOUTS = {"💻": ("run", "Run"), "👀": ("expect", "Expected"), "▶": ("do", "Do"), "🧠": ("think", "Think"), "📣": ("present", "Present"),
            "🎯": ("goal", "Goal"), "✅": ("check", "Checkpoint"), "⚠️": ("warn", "Note"), "👩‍🏫": ("teacher", "Instructor"),
            "🟢": ("optional", "Optional"), "🔎": ("note", "Note"), "🎲": ("goal", "Drill")}

CSS = """
:root{--ink:#1e273d;--muted:#5f6b7a;--accent:#0b7a75;--accent-d:#075e5a;--pale:#eef5f4;--line:#e3e8ee;--bg:#ffffff;--code:#0f172a;
--warn:#fff7e6;--warn-b:#f0c36d;--think:#f3f0ff;--think-b:#b9a7f5;--expect:#eef8f0;--expect-b:#8fd19e}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:var(--ink);background:var(--bg)}
a{color:var(--accent)}a:hover{color:var(--accent-d)}
header.site{border-bottom:1px solid var(--line);background:#fff;position:sticky;top:0;z-index:10}
header.site .in{max-width:1240px;margin:auto;padding:12px 24px;display:flex;gap:20px;align-items:center;justify-content:space-between}
header.site .brand{font-weight:700;text-decoration:none;color:var(--ink)}
header.site nav a{margin-left:18px;text-decoration:none;color:var(--muted);font-size:15px}header.site nav a:hover{color:var(--accent)}
.wrap{max-width:1240px;margin:auto;padding:0 24px}
.hero{background:var(--ink);color:#fff;padding:56px 0 48px}
.hero h1{font-size:40px;line-height:1.2;margin:0 0 12px}.hero p{color:#cfe3e1;font-size:18px;max-width:760px;margin:0 0 24px}
.btn{display:inline-block;background:var(--accent);color:#fff!important;text-decoration:none;padding:10px 18px;border-radius:8px;font-weight:600;margin:0 10px 10px 0}
.btn.ghost{background:transparent;border:1px solid #7fb3af}
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin:36px 0}
.step{background:var(--pale);border-radius:12px;padding:18px}.step b{display:block;color:var(--accent);font-size:14px;margin-bottom:4px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:18px;margin:16px 0 48px}
.card{border:1px solid var(--line);border-radius:12px;padding:18px;text-decoration:none;color:var(--ink);display:flex;flex-direction:column;gap:8px;transition:.15s}
.card:hover{border-color:var(--accent);box-shadow:0 6px 18px rgba(11,122,117,.12);transform:translateY(-2px)}
.card .num{font-size:13px;font-weight:700;color:var(--accent)}.card h3{margin:0;font-size:18px;line-height:1.3}
.card p{margin:0;color:var(--muted);font-size:14.5px;flex:1}.tags{display:flex;flex-wrap:wrap;gap:6px}
.tag{font-size:12px;background:var(--pale);color:var(--accent-d);padding:2px 8px;border-radius:99px}
.layout{display:grid;grid-template-columns:250px minmax(0,1fr);gap:40px;max-width:1240px;margin:auto;padding:28px 24px 60px}
aside.toc{position:sticky;top:72px;align-self:start;max-height:calc(100vh - 90px);overflow:auto;font-size:14px}
aside.toc b{display:block;margin-bottom:8px;color:var(--muted);text-transform:uppercase;font-size:12px;letter-spacing:.05em}
aside.toc a{display:block;padding:4px 0 4px 10px;border-left:2px solid var(--line);color:var(--muted);text-decoration:none}
aside.toc a:hover,aside.toc a.on{border-color:var(--accent);color:var(--accent)}
article{min-width:0}article h1{font-size:34px;line-height:1.25;margin:6px 0 10px}
article h2{scroll-margin-top:72px;font-size:24px;margin:40px 0 12px;padding-top:8px;border-top:1px solid var(--line)}article h3{font-size:19px;margin:28px 0 8px}
.crumb{font-size:14px;color:var(--muted)}.crumb a{text-decoration:none}
.meta{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 18px}.meta span{background:var(--pale);border-radius:8px;padding:6px 10px;font-size:14px}
.meta span b{color:var(--accent-d)}
pre{position:relative;background:var(--code);color:#e2e8f0;border-radius:10px;padding:16px 18px;overflow:auto;font-size:14px;line-height:1.55}
code{font-family:"Cascadia Code",Consolas,"SFMono-Regular",Menlo,monospace;font-size:.92em}
:not(pre)>code{background:#f1f4f8;border:1px solid var(--line);border-radius:5px;padding:1px 5px;word-break:break-word}
pre .copy{position:absolute;top:8px;right:8px;background:#334155;color:#e2e8f0;border:0;border-radius:6px;padding:4px 10px;font-size:12px;cursor:pointer}
pre .copy:hover{background:var(--accent)}
table{border-collapse:collapse;width:100%;margin:14px 0;font-size:15px;display:block;overflow-x:auto}
th,td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}th{background:var(--pale)}
blockquote{margin:16px 0;padding:12px 16px;background:var(--warn);border-left:4px solid var(--warn-b);border-radius:6px}blockquote p{margin:4px 0}
.callout{border-radius:10px;padding:12px 16px 12px 16px;margin:14px 0;background:var(--pale);border:1px solid #cfe6e3}
.callout .lbl{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:var(--accent-d);display:block;margin-bottom:2px}
.callout.expect{background:var(--expect);border-color:var(--expect-b)}.callout.expect .lbl{color:#1b7f3b}
.callout.think{background:var(--think);border-color:var(--think-b)}.callout.think .lbl{color:#5b3fc4}
.callout.warn,.callout.teacher,.callout.note{background:var(--warn);border-color:var(--warn-b)}.callout.warn .lbl,.callout.teacher .lbl,.callout.note .lbl{color:#9a6200}
.callout p{margin:0}
.cmdlabel{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:var(--accent-d);margin:18px 0 -8px}
.cmdlabel.expect{color:#1b7f3b}
article hr{display:none}
.pager{display:flex;justify-content:space-between;gap:16px;margin-top:48px;padding-top:20px;border-top:1px solid var(--line)}
.pager a{text-decoration:none;border:1px solid var(--line);border-radius:10px;padding:10px 14px;max-width:48%}.pager a:hover{border-color:var(--accent)}
.pager small{display:block;color:var(--muted)}
.mermaid{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px;margin:14px 0;text-align:center}
footer{border-top:1px solid var(--line);color:var(--muted);font-size:14px;padding:24px 0;margin-top:20px}
.learn{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:0;list-style:none;margin:12px 0}
.learn li{background:var(--pale);border-radius:10px;padding:10px 14px 10px 38px;position:relative;font-size:15px}
.learn li:before{content:"✓";position:absolute;left:14px;top:9px;color:var(--accent);font-weight:700}
.tools{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;margin:12px 0}
.tools div{border:1px solid var(--line);border-radius:10px;padding:10px 14px}.tools b{display:block;color:var(--accent-d)}.tools span{font-size:14px;color:var(--muted)}
.legend{display:flex;flex-wrap:wrap;gap:8px;font-size:13px;color:var(--muted);margin:-4px 0 10px}.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.journey{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:14px 0 36px;font-size:14px}
.journey a{border:1px solid var(--line);border-radius:10px;padding:10px 12px;text-decoration:none;color:var(--ink)}.journey a:hover{border-color:var(--accent)}
.journey b{color:var(--accent);display:block;font-size:12px}
@media(max-width:900px){.learn{grid-template-columns:1fr}.journey{grid-template-columns:1fr 1fr}}
@media(max-width:900px){.layout{grid-template-columns:1fr}aside.toc{display:none}.steps{grid-template-columns:1fr 1fr}.hero h1{font-size:30px}header.site nav{display:none}}
@media print{header.site,aside.toc,.pager,pre .copy{display:none}.layout{display:block}}
"""

JS = """
document.querySelectorAll('pre').forEach(p=>{if(p.classList.contains('mermaid'))return;const b=document.createElement('button');b.className='copy';b.textContent='Copy';
b.onclick=()=>{const t=p.querySelector('code')?.innerText||p.innerText;navigator.clipboard.writeText(t.replace(/\\nCopy$/,'')).then(()=>{b.textContent='Copied';setTimeout(()=>b.textContent='Copy',1500)})};p.appendChild(b)});
const links=[...document.querySelectorAll('aside.toc a')];if(links.length){const io=new IntersectionObserver(es=>{es.forEach(e=>{if(e.isIntersecting){links.forEach(l=>l.classList.toggle('on',l.getAttribute('href')==='#'+e.target.id))}})},{rootMargin:'-10% 0px -80% 0px'});
document.querySelectorAll('article h2[id]').forEach(h=>io.observe(h))}
"""


def page(title, body, toc="", mermaid=False, depth=""):
    nav = f'<nav><a href="{depth}index.html">All labs</a><a href="{depth}setup.html">Setup</a><a href="{REPO_URL}">GitHub</a></nav>'
    mm = ('<script type="module">import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";'
          'mermaid.initialize({startOnLoad:true,theme:"neutral"});</script>') if mermaid else ""
    main = f'<div class="layout"><aside class="toc">{toc}</aside><article>{body}</article></div>' if toc else body
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} — {html.escape(BRAND)}</title><meta name="description" content="{html.escape(TAGLINE)}">
<link rel="stylesheet" href="{depth}assets/labs.css"></head><body>
<header class="site"><div class="in"><a class="brand" href="{depth}index.html">{html.escape(BRAND)}</a>{nav}</div></header>
{main}
<footer><div class="wrap">All companies, people and data in these labs are fictional and synthetic. Regulatory references are for orientation only.</div></footer>
<script src="{depth}assets/labs.js"></script>{mm}</body></html>"""


def _fix_lists(md: str) -> str:
    """Python-Markdown needs a blank line before a list; GitHub does not. Add it (outside code fences)."""
    out, fence, prev = [], False, ""
    item = re.compile(r"^\s*(\d+\.|[-*+])\s+")
    for line in md.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and item.match(line) and prev.strip() and not item.match(prev) and not prev.lstrip().startswith(("|", "```")) and not prev.startswith("   "):
            out.append("")
        out.append(line)
        prev = line
    return "\n".join(out)


def _callout(cls, label, inner):
    m = re.match(r"<strong>([^<]{1,30}?):?</strong>:?\s*", inner)
    if m:
        label, inner = m.group(1), inner[m.end():]
    if not inner.strip():
        return f'<div class="cmdlabel {cls}">{label}</div>'
    return f'<div class="callout {cls}"><span class="lbl">{label}</span><p>{inner}</p></div>'


def md_to_html(md: str) -> tuple[str, list[tuple[str, str]], dict, bool]:
    lines = md.splitlines()
    title = lines[0].lstrip("# ").strip()
    meta = dict(re.findall(r"\*\*(\w[\w ]*?):\*\*\s*([^·\n]+)", lines[2] if len(lines) > 2 else ""))
    body_md = _fix_lists("\n".join(lines[3:] if meta else lines[1:]))
    conv = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"], extension_configs={"toc": {"permalink": False}})
    out = conv.convert(body_md)
    has_mermaid = 'class="language-mermaid"' in out
    out = re.sub(r'<pre><code class="language-mermaid">(.*?)</code></pre>', lambda m: f'<pre class="mermaid">{m.group(1)}</pre>', out, flags=re.S)
    for emo, (cls, lbl) in CALLOUTS.items():
        out = re.sub(rf"<p>{re.escape(emo)}\ufe0f?\s*(.*?)</p>", lambda m, c=cls, l=lbl: _callout(c, l, m.group(1)), out, flags=re.S)
    out = re.sub(r"<blockquote>\s*(<div class=\"callout[^\"]*\">.*?</div>)\s*</blockquote>", r"\1", out, flags=re.S)
    toc = [(t["id"], re.sub(r"<[^>]+>", "", t["name"])) for t in conv.toc_tokens for t in [t]]
    return title, toc, out, has_mermaid, meta


INFO_TOC = [("learn", "What you will learn"), ("architecture", "Architecture"), ("tools", "Tools and tech stack")]
LEGEND = [("#004AAD", "AI and core logic"), ("#3257B8", "Application code"), ("#E2F2EC", "Data and systems"), ("#FCEFD9", "Human decision"),
          ("#FBE6E6", "Security control"), ("#EEE8FA", "Evaluation and observability"), ("#FFFFFF", "Input or user")]


def info_html(n, skip_learn=False):
    i = LAB_INFO[n]
    learn = "".join(f"<li>{html.escape(x)}</li>" for x in i["learn"])
    leg = "".join(f'<span><i style="background:{c};border:1px solid #c9d1dc"></i>{t}</span>' for c, t in LEGEND)
    tools = "".join(f"<div><b>{html.escape(a)}</b><span>{html.escape(b)}</span></div>" for a, b in i["tools"])
    cap = i.get("arch_caption", "This is the solution you build in this lab, with the file or tool behind each box.")
    head = "" if skip_learn else f'<h2 id="learn">What you will learn</h2><ul class="learn">{learn}</ul>'
    return (head +
            f'<h2 id="architecture">Architecture</h2><p>{html.escape(cap)}</p>'
            f'<div class="legend">{leg}</div><pre class="mermaid">{html.escape(i["arch"] + MERMAID_CLASSES)}</pre>'
            f'<h2 id="tools">Tools and tech stack</h2><p>Everything is free and open source, and runs on your own laptop.</p><div class="tools">{tools}</div>')


def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "assets").mkdir(exist_ok=True)
    (OUT / "assets" / "labs.css").write_text(CSS.strip(), encoding="utf-8")
    (OUT / "assets" / "labs.js").write_text(JS.strip(), encoding="utf-8")
    mods = sorted((p for p in H.glob("Module*_*") if (p / "README.md").exists()), key=lambda p: int(re.match(r"Module(\d+)", p.name).group(1)))
    infos = []
    for p in mods:
        n = int(re.match(r"Module(\d+)", p.name).group(1))
        title, toc, body, mm, meta = md_to_html((p / "README.md").read_text(encoding="utf-8"))
        infos.append((n, p.name, title, toc, body, mm, meta))

    # setup page
    title, toc, body, mm, meta = md_to_html((H / "00_LAB_SETUP.md").read_text(encoding="utf-8"))
    tochtml = "<b>On this page</b>" + "".join(f'<a href="#{i}">{html.escape(t)}</a>' for i, t in toc)
    (OUT / "setup.html").write_text(page("Setup", f'<div class="crumb"><a href="index.html">All labs</a> › Setup</div><h1>{html.escape(title)}</h1>{body}', tochtml, mm), encoding="utf-8")

    for k, (n, folder, title, toc, body, mm, meta) in enumerate(infos):
        tochtml = "<b>On this page</b>" + "".join(f'<a href="#{i}">{html.escape(t)}</a>' for i, t in toc)
        metahtml = '<div class="meta">' + "".join(f"<span><b>{html.escape(a)}:</b> {html.escape(b.strip())}</span>" for a, b in meta.items()) + \
                   f'<span><b>Folder:</b> <code>{folder}</code></span></div>'
        prev = infos[k - 1] if k else None
        nxt = infos[k + 1] if k + 1 < len(infos) else None
        pager = '<div class="pager">' + (f'<a href="module-{prev[0]:02d}.html"><small>← Previous</small>{html.escape(prev[2])}</a>' if prev else "<span></span>") + \
                (f'<a href="module-{nxt[0]:02d}.html" style="text-align:right"><small>Next →</small>{html.escape(nxt[2])}</a>' if nxt else "<span></span>") + "</div>"
        start = (f'<div class="callout"><span class="lbl">Before you start</span><p>Complete the <a href="setup.html">setup</a> once (clone the repository, create the virtual environment, choose a model). '
                 f'Then open a terminal in the <code>{folder}</code> folder of the repository, activate the virtual environment, and follow the steps below. Check your work at any time with <code>python check_lab.py</code>.</p></div>')
        own_learn = any(t == "What you will learn" for _, t in toc)
        info = info_html(n, own_learn)
        tochtml = "<b>On this page</b>" + "".join(f'<a href="#{i}">{t}</a>' for i, t in INFO_TOC if not (own_learn and i == "learn")) + "".join(f'<a href="#{i}">{html.escape(t)}</a>' for i, t in toc)
        art = f'<div class="crumb"><a href="index.html">All labs</a> › Module {n}</div><h1>{html.escape(title)}</h1>{metahtml}{start}{info}{body}{pager}'
        (OUT / f"module-{n:02d}.html").write_text(page(title, art, tochtml, True), encoding="utf-8")

    cards = []
    for n, folder, title, toc, body, mm, meta in infos:
        short = re.sub(r"^Module \d+( Lab| Capstone)?:\s*", "", title)
        tags = "".join(f'<span class="tag">{html.escape(meta.get(k, "").strip().split(" (")[0])}</span>' for k in ("Industry", "Time") if meta.get(k))
        tags += "".join(f'<span class="tag">{html.escape(t.split(" (")[0])}</span>' for t, _ in LAB_INFO[n]["tools"][:3])
        cards.append(f'<a class="card" href="module-{n:02d}.html"><span class="num">MODULE {n}</span><h3>{html.escape(short)}</h3>'
                     f'<p>{html.escape(BLURB.get(n, ""))}</p><div class="tags">{tags}</div></a>')
    journey = [f'<a href="module-{n:02d}.html"><b>MODULE {n}</b>{html.escape(JOURNEY[n])}</a>' for n, *_ in infos]
    idx = f"""<section class="hero"><div class="wrap"><h1>{html.escape(BRAND)}</h1><p>{html.escape(TAGLINE)}</p>
<a class="btn" href="setup.html">Start with the setup</a><a class="btn ghost" href="{REPO_URL}">Open the GitHub repository</a></div></section>
<div class="wrap"><div class="steps">
<div class="step"><b>1 · Clone</b><code>git clone {REPO_URL}.git</code>. Every lab is a folder <code>ModuleN_&lt;Case&gt;</code> with code, synthetic data and templates.</div>
<div class="step"><b>2 · Set up once</b>Python 3.10+, a virtual environment, and a model: local Ollama (free), a cheap API, or offline mock mode.</div>
<div class="step"><b>3 · Follow the steps</b>Each lab is a step-by-step guide: what to run, what you should see, what to think about.</div>
<div class="step"><b>4 · Self-check</b>Run <code>python check_lab.py</code> in a lab folder: it verifies the lab end to end.</div></div>
<h2>The labs</h2><div class="grid">{''.join(cards)}</div>
<h2>How the labs connect</h2><p>Each lab hands an artefact to the next one. Together they build one enterprise AI solution, from discovery to the executive readout.</p>
<div class="journey">{''.join(journey)}</div></div>"""
    (OUT / "index.html").write_text(page("All labs", idx), encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Written {len(infos) + 2} pages to {OUT}")


if __name__ == "__main__":
    import sys
    if "--out" in sys.argv:
        OUT = Path(sys.argv[sys.argv.index("--out") + 1]).resolve()
    main()
