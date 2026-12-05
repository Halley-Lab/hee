"""Render `docs/*.md` into static HTML documentation under `_site/docs/` (zero external dependencies).

Keeps `docs/*.md` in the repository and `https://halley-lab.github.io/hee/docs/` 100% identical from one source.
"""

from __future__ import annotations

import html
from pathlib import Path
import re
from typing import Dict, List, Tuple

DOC_PAGES: Tuple[Tuple[str, str, str], ...] = (
    ("contributing.md", "index.html", "Getting Started"),
    ("scoring.md", "scoring.html", "Scoring"),
    ("review.md", "review.html", "Admission & Challenges"),
    ("agents.md", "agents.html", "CLI & Primitives"),
    ("evaluation.md", "evaluation.html", "Evaluating a Model"),
)

MD_TO_HTML: Dict[str, str] = {src: ("./" if out == "index.html" else out) for src, out, _ in DOC_PAGES}

DOC_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__TITLE__ · HEE Docs</title>
<meta name="description" content="Documentation for Humanity's Endless Exam (HEE): __TITLE__." />
<meta property="og:title" content="__TITLE__ · Humanity's Endless Exam" />
<meta property="og:description" content="Documentation for Humanity's Endless Exam (HEE): __TITLE__." />
<meta property="og:type" content="website" />
<meta property="og:image" content="https://halley-lab.github.io/hee/assets/og.png" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:image" content="https://halley-lab.github.io/hee/assets/og.png" />
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%231b1b1a'/%3E%3Cpath d='M6 16c0-2.7 2-4.7 4.4-4.7 3.5 0 5 9.4 8.5 9.4 2.4 0 4.4-2 4.4-4.7s-2-4.7-4.4-4.7c-3.5 0-5 9.4-8.5 9.4C8 20.7 6 18.7 6 16z' fill='none' stroke='white' stroke-width='2.6' stroke-linecap='round'/%3E%3C/svg%3E" />
<style>
  :root {
    --bg: #ffffff; --surface: #f7f7f5; --chip: #f1f0ed;
    --border: #e6e4df; --border-strong: #d3d0c9;
    --text: #1b1b1a; --muted: #43413d; --subtle: #686560; --faint: #9a968e;
    --accent: #1f4f8a; --accent-soft: #edf2f9;
    --sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    --serif: "Iowan Old Style", "Source Serif Pro", "Source Serif 4", Charter, Georgia, serif;
    --mono: ui-monospace, SFMono-Regular, "SF Mono", "JetBrains Mono", Menlo, Consolas, monospace;
    color-scheme: light;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #121211; --surface: #1a1a18; --chip: #232320;
      --border: #2b2a27; --border-strong: #3b3a36;
      --text: #ecebe7; --muted: #c6c3bc; --subtle: #9c9990; --faint: #6f6c65;
      --accent: #93b4dc; --accent-soft: #19212c;
      color-scheme: dark;
    }
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: var(--bg); color: var(--text); font-family: var(--sans); font-size: 14.5px; line-height: 1.68; -webkit-font-smoothing: antialiased; }
  a { color: inherit; text-decoration: none; }
  code, .mono { font-family: var(--mono); }
  button { font: inherit; color: inherit; background: none; border: 0; cursor: pointer; }

  .nav { position: sticky; top: 0; z-index: 20; background: color-mix(in srgb, var(--bg) 92%, transparent); backdrop-filter: blur(8px); border-bottom: 1px solid var(--border); }
  .nav-inner { max-width: 1080px; margin: 0 auto; padding: 14px 24px; display: flex; justify-content: space-between; align-items: center; gap: 16px; }
  .brand { display: flex; align-items: center; gap: 10px; font-family: var(--serif); font-weight: 600; font-size: 16px; white-space: nowrap; }
  .logo { width: 24px; height: 24px; border-radius: 5px; background: var(--text); display: grid; place-items: center; }
  .logo svg { width: 17px; height: 17px; fill: none; stroke: var(--bg); stroke-width: 2.2; stroke-linecap: round; }
  .nav-links { display: flex; align-items: center; gap: 22px; font-size: 13.5px; color: var(--subtle); }
  .nav-links a:hover { color: var(--text); }
  .nav-links a.active { color: var(--text); font-weight: 600; }
  @media (max-width: 640px) { .nav-links { gap: 14px; } .nav-links .hide-sm { display: none; } .brand-name { display: none; } }

  .wrap { max-width: 1080px; margin: 0 auto; padding: 40px 24px 72px; display: grid; grid-template-columns: 216px minmax(0, 1fr); gap: 52px; align-items: start; }
  @media (max-width: 820px) { .wrap { grid-template-columns: 1fr; gap: 24px; padding: 24px 16px 56px; } .nav-inner { padding-left: 16px; padding-right: 16px; } }

  .sidebar { position: sticky; top: 76px; font-size: 13.5px; }
  .side-label { font-size: 11.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; color: var(--faint); margin-bottom: 10px; }
  .side-nav { list-style: none; display: grid; gap: 3px; }
  .side-nav a { display: block; padding: 6px 10px; border-radius: 6px; color: var(--muted); }
  .side-nav a:hover { color: var(--text); background: var(--surface); }
  .side-nav a.active { color: var(--accent); background: var(--accent-soft); font-weight: 600; }
  .toc { list-style: none; margin: 6px 0 8px 14px; padding-left: 10px; border-left: 1px solid var(--border); display: grid; gap: 4px; font-size: 12.5px; }
  .toc a { display: block; padding: 2px 6px; color: var(--subtle); border-radius: 4px; }
  .toc a:hover { color: var(--text); background: transparent; }
  @media (max-width: 820px) {
    .sidebar { position: static; border-bottom: 1px solid var(--border); padding-bottom: 14px; }
    .side-nav { display: flex; flex-wrap: wrap; gap: 6px; }
    .toc { display: none; }
  }

  .doc { max-width: 760px; min-width: 0; }
  .doc-meta { display: flex; justify-content: space-between; align-items: center; gap: 12px; font-size: 12.5px; color: var(--faint); margin-bottom: 10px; }
  .doc-meta a:hover { color: var(--accent); }
  .doc h1 { font-family: var(--serif); font-size: 30px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.2; margin-bottom: 16px; }
  .doc h2 { font-family: var(--serif); font-size: 20px; font-weight: 600; letter-spacing: -0.005em; margin: 36px 0 12px; padding-top: 20px; border-top: 1px solid var(--border); scroll-margin-top: 72px; }
  .doc h1 + p + h2, .doc h2:first-of-type { border-top: 0; padding-top: 6px; }
  .doc h3 { font-size: 15px; font-weight: 600; margin: 24px 0 8px; scroll-margin-top: 72px; }
  .doc p { color: var(--muted); margin: 0 0 14px; }
  .doc strong { color: var(--text); font-weight: 600; }
  .doc a { color: var(--accent); }
  .doc a:hover { text-decoration: underline; }
  .doc ul, .doc ol { color: var(--muted); margin: 0 0 16px 20px; display: grid; gap: 6px; }
  .doc li > code, .doc p > code, .doc td > code, .doc h2 > code, .doc h3 > code { font-size: 0.88em; background: var(--chip); color: var(--text); padding: 1.5px 5px; border-radius: 4px; }
  .doc hr { border: 0; border-top: 1px solid var(--border); margin: 28px 0; }
  .doc blockquote { border-left: 3px solid var(--border-strong); padding: 4px 0 4px 14px; color: var(--subtle); margin: 0 0 16px; }

  .table-wrap { overflow-x: auto; margin: 0 0 18px; border: 1px solid var(--border); border-radius: 8px; }
  .doc table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
  .doc th { text-align: left; font-size: 12px; font-weight: 600; color: var(--subtle); background: var(--surface); padding: 9px 12px; border-bottom: 1px solid var(--border); white-space: nowrap; }
  .doc td { padding: 9px 12px; border-bottom: 1px solid var(--border); color: var(--muted); vertical-align: top; }
  .doc tr:last-child td { border-bottom: 0; }

  .code-block { position: relative; margin: 0 0 16px; }
  .code-block pre { background: var(--surface); border: 1px solid var(--border); color: var(--text); padding: 12px 56px 12px 14px; border-radius: 8px; font-family: var(--mono); font-size: 12.5px; line-height: 1.6; overflow-x: auto; white-space: pre; }
  .copy-btn { position: absolute; top: 8px; right: 10px; font-size: 11.5px; color: var(--faint); padding: 2px 6px; border-radius: 4px; }
  .copy-btn:hover { color: var(--text); background: var(--chip); }
  pre.mermaid { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 18px 14px; margin: 0 0 18px; overflow-x: auto; text-align: center; }

  .pager { margin-top: 48px; padding-top: 20px; border-top: 1px solid var(--border); display: flex; justify-content: space-between; gap: 16px; font-size: 13.5px; }
  .pager a { color: var(--muted); }
  .pager a:hover { color: var(--accent); text-decoration: none; }
  .pager span { display: block; font-size: 11.5px; color: var(--faint); }

  .footer { max-width: 1080px; margin: 0 auto; padding: 20px 24px 48px; border-top: 1px solid var(--border); display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px 20px; font-size: 12px; color: var(--faint); }
  .footer a:hover { color: var(--text); }
</style>
</head>
<body>
<nav class="nav">
  <div class="nav-inner">
    <a href="../" class="brand" aria-label="HEE homepage"><span class="logo"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4.5 12c0-2 1.5-3.5 3.3-3.5 2.6 0 3.8 7 6.4 7 1.8 0 3.3-1.5 3.3-3.5s-1.5-3.5-3.3-3.5c-2.6 0-3.8 7-6.4 7-1.8 0-3.3-1.5-3.3-3.5z"/></svg></span><span class="brand-name">Humanity's Endless Exam</span></a>
    <div class="nav-links">
      <a href="../#leaderboards">Leaderboard</a>
      <a href="../#problems">Problems</a>
      <a href="../#contribute" class="hide-sm">Contribute</a>
      <a href="./" class="active">Docs</a>
      <a href="__REPO__" target="_blank" rel="noopener">GitHub ↗</a>
    </div>
  </div>
</nav>

<div class="wrap">
  <aside class="sidebar">
    <div class="side-label">Documentation</div>
    <ul class="side-nav">__SIDEBAR__</ul>
  </aside>
  <article class="doc">
    <div class="doc-meta">
      <span>HEE Documentation</span>
      <a href="__REPO__/blob/main/docs/__SRC__" target="_blank" rel="noopener">Source: docs/__SRC__ ↗</a>
    </div>
    __BODY__
    __PAGER__
  </article>
</div>

<footer class="footer">
  <span>Humanity's Endless Exam · Documentation synced from <code>docs/__SRC__</code></span>
  <span><a href="../">Homepage</a> · <a href="../problems.json">problems.json</a> · <a href="../llms.txt">llms.txt</a> · <a href="__REPO__" target="_blank" rel="noopener">GitHub</a></span>
</footer>
<script>
document.addEventListener('click', (e) => {
  const btn = e.target.closest('.copy-btn');
  if (!btn) return;
  const code = btn.parentElement.querySelector('code');
  if (!code || !navigator.clipboard) return;
  navigator.clipboard.writeText(code.textContent.replace(/\\n$/, '')).then(() => {
    const prev = btn.textContent;
    btn.textContent = 'Copied';
    setTimeout(() => { btn.textContent = prev; }, 1200);
  });
});
</script>
__MERMAID__
</body>
</html>
"""

MERMAID_SCRIPT = """<script type="module">
import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
const dark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
mermaid.initialize({ startOnLoad: true, theme: dark ? 'dark' : 'neutral', securityLevel: 'strict' });
</script>"""


def _slug(text: str) -> str:
    clean = re.sub(r"`([^`]*)`", r"\1", text)
    clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", clean)
    s = re.sub(r"[^a-z0-9]+", "-", clean.lower()).strip("-")
    return s or "section"


def _rewrite_href(href: str, repo_url: str) -> str:
    base, sep, frag = href.partition("#")
    suffix = f"#{frag}" if sep else ""
    if base in MD_TO_HTML:
        return MD_TO_HTML[base] + suffix
    if base.startswith("../skills/"):
        return f"{repo_url}/blob/main/{base[3:]}{suffix}"
    if base.startswith("../"):
        return f"{repo_url}/blob/main/{base[3:]}{suffix}"
    return href


def _inline(text: str, repo_url: str) -> str:
    codes: List[str] = []

    def _stash_code(m: re.Match[str]) -> str:
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE{len(codes) - 1}\x00"

    s = re.sub(r"`([^`]+)`", _stash_code, text)
    s = html.escape(s, quote=False)

    def _link(m: re.Match[str]) -> str:
        label, raw_url = m.group(1), html.unescape(m.group(2).strip())
        url = _rewrite_href(raw_url, repo_url)
        ext = ' target="_blank" rel="noopener"' if url.startswith(("http://", "https://")) and "github.io/hee" not in url else ""
        return f'<a href="{html.escape(url, quote=True)}"{ext}>{label}</a>'

    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link, s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    for idx, val in enumerate(codes):
        s = s.replace(f"\x00CODE{idx}\x00", val)
    return s


def _split_row(line: str) -> List[str]:
    row = line.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|"):
        row = row[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", row)]


def render_markdown(md: str, repo_url: str) -> Tuple[str, str, List[Tuple[str, str]], bool]:
    """Return `(page_title, html_body, h2_toc, uses_mermaid)`."""
    lines = md.splitlines()
    out: List[str] = []
    toc: List[Tuple[str, str]] = []
    title = "Documentation"
    has_mermaid = False
    i, n = 0, len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip().split()[0] if stripped[3:].strip() else ""
            i += 1
            buf: List[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            body = "\n".join(buf)
            if lang == "mermaid":
                has_mermaid = True
                out.append(f'<pre class="mermaid">{html.escape(body)}</pre>')
            else:
                out.append(
                    f'<div class="code-block"><pre><code>{html.escape(body)}</code></pre>'
                    '<button class="copy-btn" type="button">Copy</button></div>'
                )
            continue

        # Horizontal rule
        if re.fullmatch(r"-{3,}|\*{3,}", stripped):
            out.append("<hr />")
            i += 1
            continue

        # Headings
        hm = re.match(r"^(#{1,6})\s+(.+?)\s*$", stripped)
        if hm:
            lvl, htext = len(hm.group(1)), hm.group(2)
            rendered = _inline(htext, repo_url)
            if lvl == 1:
                title = re.sub(r"<[^>]+>", "", rendered)
                out.append(f"<h1>{rendered}</h1>")
            elif lvl == 2:
                hid = _slug(htext)
                toc.append((hid, re.sub(r"<[^>]+>", "", rendered)))
                out.append(f'<h2 id="{hid}">{rendered}</h2>')
            else:
                hid = _slug(htext)
                out.append(f'<h{lvl} id="{hid}">{rendered}</h{lvl}>')
            i += 1
            continue

        # Table
        if "|" in stripped and i + 1 < n and re.match(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$", lines[i + 1]):
            headers = _split_row(lines[i])
            i += 2
            rows: List[List[str]] = []
            while i < n and "|" in lines[i] and lines[i].strip():
                rows.append(_split_row(lines[i]))
                i += 1
            esc_pipe = r"\|"
            thead = "".join(f"<th>{_inline(c.replace(esc_pipe, '|'), repo_url)}</th>" for c in headers)
            tbody = "".join(
                "<tr>" + "".join(f"<td>{_inline(c.replace(esc_pipe, '|'), repo_url)}</td>" for c in r) + "</tr>"
                for r in rows
            )
            out.append(f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table></div>')
            continue

        # Blockquote
        if stripped.startswith(">"):
            qbuf: List[str] = []
            while i < n and lines[i].strip().startswith(">"):
                qline = re.sub(r"^\s*>\s?", "", lines[i]).strip()
                if not qline.startswith("[!"):
                    qbuf.append(qline)
                i += 1
            out.append(f"<blockquote><p>{_inline(' '.join(qbuf), repo_url)}</p></blockquote>")
            continue

        # Lists (unordered or ordered, supporting wrapped continuation lines)
        lm = re.match(r"^(\s*)([-*]|\d+\.)\s+(.+)$", line)
        if lm:
            ordered = lm.group(2)[0].isdigit()
            tag = "ol" if ordered else "ul"
            items: List[List[str]] = []
            while i < n:
                cur = lines[i]
                if not cur.strip():
                    break
                m_item = re.match(r"^(\s*)([-*]|\d+\.)\s+(.+)$", cur)
                if m_item and (m_item.group(2)[0].isdigit() == ordered):
                    items.append([m_item.group(3).strip()])
                    i += 1
                elif items and cur.startswith(("  ", "\t")) and not cur.strip().startswith(("```", "#", "|")):
                    items[-1].append(cur.strip())
                    i += 1
                else:
                    break
            lis = "".join(f"<li>{_inline(' '.join(parts), repo_url)}</li>" for parts in items)
            out.append(f"<{tag}>{lis}</{tag}>")
            continue

        # Paragraph
        # No block matched this line. Consume it even if it resembles a block delimiter.
        pbuf = [stripped]
        i += 1
        while i < n:
            cur = lines[i]
            cs = cur.strip()
            if (
                not cs
                or cs.startswith(("```", "#", ">"))
                or re.fullmatch(r"-{3,}|\*{3,}", cs)
                or re.match(r"^(\s*)([-*]|\d+\.)\s+", cur)
                or ("|" in cs and i + 1 < n and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]))
            ):
                break
            pbuf.append(cs)
            i += 1
        out.append(f"<p>{_inline(' '.join(pbuf), repo_url)}</p>")

    return title, "\n".join(out), toc, has_mermaid


def build_docs_site(repo_root: Path, out_dir: Path, repo_url: str) -> None:
    docs_src = repo_root / "docs"
    if not docs_src.is_dir():
        return
    docs_out = out_dir / "docs"
    docs_out.mkdir(parents=True, exist_ok=True)

    available = [(src, out_name, label) for src, out_name, label in DOC_PAGES if (docs_src / src).is_file()]
    for idx, (src, out_name, label) in enumerate(available):
        md_text = (docs_src / src).read_text(encoding="utf-8")
        page_title, body_html, toc, has_mermaid = render_markdown(md_text, repo_url)

        side_items: List[str] = []
        for s_src, s_out, s_label in available:
            href = "./" if s_out == "index.html" else s_out
            cls = ' class="active"' if s_src == src else ""
            sub_toc = ""
            if s_src == src and toc:
                sub_toc = '<ul class="toc">' + "".join(
                    f'<li><a href="#{hid}">{htxt}</a></li>' for hid, htxt in toc
                ) + "</ul>"
            side_items.append(f'<li><a href="{href}"{cls}>{html.escape(s_label)}</a>{sub_toc}</li>')

        prev_link = next_link = "<span></span>"
        if idx > 0:
            _, p_out, p_label = available[idx - 1]
            p_href = "./" if p_out == "index.html" else p_out
            prev_link = f'<a href="{p_href}"><span>← Previous</span>{html.escape(p_label)}</a>'
        if idx + 1 < len(available):
            _, n_out, n_label = available[idx + 1]
            next_link = f'<a href="{n_out}" style="text-align:right"><span>Next →</span>{html.escape(n_label)}</a>'
        pager = f'<nav class="pager">{prev_link}{next_link}</nav>'

        rendered_page = (
            DOC_TEMPLATE.replace("__TITLE__", html.escape(page_title or label))
            .replace("__SIDEBAR__", "".join(side_items))
            .replace("__BODY__", body_html)
            .replace("__PAGER__", pager)
            .replace("__SRC__", src)
            .replace("__REPO__", repo_url)
            .replace("__MERMAID__", MERMAID_SCRIPT if has_mermaid else "")
        )
        (docs_out / out_name).write_text(rendered_page, encoding="utf-8")
        if out_name == "index.html":
            (docs_out / "contributing.html").write_text(rendered_page, encoding="utf-8")
