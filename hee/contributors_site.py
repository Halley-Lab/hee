"""Static Contributors page (`_site/contributors.html`) for Humanity's Endless Exam."""

from __future__ import annotations

from html import escape
from pathlib import Path
import re
from typing import Any, Dict, List

from hee import CANARY, PROJECT_TITLE
from hee.site_theme import FAVICON_TAGS, LOGO_SVG, SITE_CSS


CONTRIBUTORS_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Contributors · __PROJECT_TITLE__</title>
<meta name="description" content="Contributors and participating institutions behind Humanity's Endless Exam (HEE)." />
<meta property="og:title" content="Contributors · __PROJECT_TITLE__" />
<meta property="og:description" content="Contributors and participating institutions behind Humanity's Endless Exam (HEE)." />
<meta property="og:type" content="website" />
<meta property="og:url" content="https://halley-lab.github.io/hee/contributors.html" />
<meta property="og:image" content="https://halley-lab.github.io/hee/assets/og.png" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:image" content="https://halley-lab.github.io/hee/assets/og.png" />
""" + FAVICON_TAGS + """
<style>
""" + SITE_CSS + """
  .team-main { max-width: 1080px; margin: 0 auto; padding: 36px 24px 72px; }
  @media (max-width: 640px) { .team-main { padding: 24px 16px 56px; } }

  .breadcrumb { display: flex; align-items: center; gap: 8px; font-size: 12.5px; color: var(--faint); margin-bottom: 18px; }
  .breadcrumb a { color: var(--subtle); }
  .breadcrumb a:hover { color: var(--accent); }

  .team-header { max-width: 720px; margin-bottom: 34px; }
  .team-header h1 { font-family: var(--serif); font-size: clamp(34px, 4.2vw, 52px); font-weight: 600; letter-spacing: -0.03em; line-height: 1.08; margin-bottom: 12px; }
  .team-header p { color: var(--muted); font-size: 15.5px; line-height: 1.65; }

  .team-grid { list-style: none; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
  @media (max-width: 920px) { .team-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  @media (max-width: 560px) { .team-grid { grid-template-columns: 1fr; } }

  .team-card { display: grid; grid-template-columns: 56px minmax(0, 1fr); align-items: center; gap: 14px; padding: 16px 18px; background: var(--card); border: 1px solid var(--border-strong); border-radius: 9px; transition: border-color .16s ease, transform .16s ease, box-shadow .16s ease; }
  @media (hover: hover) and (pointer: fine) {
    .team-card:hover { border-color: var(--subtle); transform: translateY(-2px); box-shadow: 0 8px 22px -12px rgba(27, 27, 26, .24); }
  }
  .team-avatar { position: relative; width: 56px; height: 56px; border-radius: 50%; overflow: hidden; display: flex; align-items: center; justify-content: center; background: var(--surface); border: 1px solid var(--border); font: 600 15px/1 var(--mono); color: var(--subtle); letter-spacing: 0.02em; text-transform: uppercase; flex: none; }
  .team-avatar::before { content: attr(data-initials); }
  .team-avatar img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; background: var(--card); }

  .team-info { min-width: 0; }
  .team-info h3 { font: 600 15px/1.3 var(--mono); letter-spacing: -0.01em; overflow-wrap: anywhere; }
  .team-info h3 a:hover { color: var(--accent); }
  .team-affil { margin-top: 3px; color: var(--muted); font-size: 13px; line-height: 1.45; font-weight: 500; overflow-wrap: anywhere; }
  .team-meta { margin-top: 3px; color: var(--subtle); font-size: 12px; line-height: 1.4; }

  .institutions { margin-top: 56px; }
  .kicker { font-size: 12px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--faint); margin-bottom: 6px; }
  .institutions h2 { font-family: var(--serif); font-size: clamp(24px, 2.6vw, 30px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.2; }
  .institutions-desc { font-size: 14px; color: var(--subtle); margin-top: 6px; margin-bottom: 18px; }
  .institution-card { padding: 18px; background: var(--card); border: 1px solid var(--border-strong); border-radius: 9px; }
  .institution-grid { list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; }
  .institution-grid li { display: flex; align-items: center; justify-content: center; text-align: center; padding: 12px 16px; border-radius: 7px; background: var(--surface); border: 1px solid var(--border); font-family: var(--serif); font-size: 15px; font-weight: 600; color: var(--text); line-height: 1.35; }

  .affil-note { margin-top: 36px; padding: 14px 18px; border-radius: 8px; background: var(--surface); border: 1px solid var(--border); font-size: 13px; color: var(--muted); line-height: 1.6; }
  .affil-note b { color: var(--text); font-weight: 600; }

  .team-cta { margin-top: 16px; padding: 18px 22px; border-radius: 9px; border: 1px solid var(--border-strong); background: var(--card); display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px 20px; font-size: 14.5px; }
  .team-cta > span { color: var(--muted); }
  .team-cta a { font-weight: 600; color: var(--accent); }
  .team-cta a:hover { text-decoration: underline; text-underline-offset: 2px; }

  .empty { padding: 36px 18px; text-align: center; color: var(--subtle); border: 1px solid var(--border); border-radius: 9px; background: var(--surface); }

  .footer { max-width: 1080px; margin: 0 auto; padding: 20px 24px 48px; border-top: 1px solid var(--border); display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px 20px; font-size: 12px; color: var(--faint); }
  .footer a:hover { color: var(--text); }
  @media (prefers-reduced-motion: reduce) { .team-card { transition: none !important; transform: none !important; } }
</style>
</head>
<body>
<nav class="nav">
  <div class="nav-inner">
    <a href="./" class="brand" aria-label="HEE homepage"><span class="logo">""" + LOGO_SVG + """</span><span class="brand-name">Humanity's Endless Exam</span></a>
    <div class="nav-links">
      <a href="./#leaderboards">Leaderboard</a>
      <a href="./#problems">Problems</a>
      <a href="./#how" class="hide-sm">How it works</a>
      <a href="./#contribute" class="hide-sm">Contribute</a>
      <a href="contributors.html" aria-current="page">Contributors</a>
      <a href="docs/">Docs</a>
      <a href="__REPO__" class="gh" aria-label="GitHub repository" target="_blank" rel="noopener"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/></svg><span class="hide-sm">GitHub</span></a>
    </div>
  </div>
</nav>

<main class="team-main">
  <div class="breadcrumb"><a href="./">Humanity's Endless Exam</a><span>/</span><span>Contributors</span></div>

  <header class="team-header">
    <h1>Who We Are</h1>
    <p>Thank you to everyone who has proposed, formalized, or solved a verified problem in Humanity's Endless Exam.</p>
  </header>

  __TEAM_GRID__

  __INSTITUTIONS__

  <div class="affil-note">
    <b>Optional affiliation:</b> you may include <code>affiliation: "Your University or Lab"</code> (or <code>AFFILIATION = "..."</code> in Python) in any problem, formalization, or solution file so your institution can be displayed here. Omitting it is completely fine; if your affiliation differs across tasks, your most recent submission takes precedence.
  </div>

  <div class="team-cta">
    <span>Want to see your name here?</span>
    <a href="./#contribute">Become a contributor <span aria-hidden="true">&rarr;</span></a>
  </div>
  <!-- __CANARY__ -->
</main>

<footer class="footer">
  <span>Humanity's Endless Exam · <a href="https://github.com/Halley-Lab">Halley-Lab</a> · MIT License · rev __REV__</span>
  <span><a href="./">Homepage</a> · <a href="docs/">Docs</a> · <a href="problems.json">problems.json</a> · <a href="llms.txt">llms.txt</a> · <a href="__REPO__" target="_blank" rel="noopener">GitHub</a></span>
</footer>
<script>
document.querySelectorAll(".team-avatar img").forEach((img) => {
  const drop = () => img.remove();
  img.addEventListener("error", drop);
  if (img.complete && img.naturalWidth === 0) drop();
});
</script>
</body>
</html>
"""


def _initials_of(handle: str) -> str:
    raw = (handle or "").lstrip("@").strip()
    if not raw:
        return "?"
    parts = [p for p in re.split(r"[-_\s]+", raw) if p]
    if len(parts) >= 2:
        return (parts[0][0] + parts[-1][0]).upper()
    caps = [ch for ch in raw if ch.isupper()]
    if len(caps) >= 2:
        return (caps[0] + caps[1]).upper()
    alnum = re.sub(r"[^A-Za-z0-9]", "", raw)
    return (alnum[:2] or raw[0]).upper()


def _role_summary(person: Dict[str, Any]) -> str:
    parts: List[str] = []
    prop = int(person.get("proposed", 0))
    form = int(person.get("formalized", 0))
    solv = int(person.get("solved", 0))
    if prop:
        parts.append(f"{prop} problem" + ("s" if prop != 1 else ""))
    if form:
        parts.append(f"{form} formalization" + ("s" if form != 1 else ""))
    if solv:
        parts.append(f"{solv} solution" + ("s" if solv != 1 else ""))
    return " · ".join(parts)


def build_contributors_site(snap: Dict[str, Any], out_dir: Path, repo_url: str) -> Path:
    contributors: List[Dict[str, Any]] = list(snap.get("contributors", []))
    institutions: List[str] = list(snap.get("institutions", []))

    if contributors:
        cards: List[str] = []
        for person in contributors:
            handle = str(person.get("handle", ""))
            login = handle.lstrip("@")
            initials = _initials_of(handle)
            aff = str(person.get("affiliation", "") or "").strip()
            meta = _role_summary(person)
            avatar_img = (
                f'<img src="https://github.com/{escape(login, quote=True)}.png?size=112" '
                'alt="" width="56" height="56" loading="lazy" />'
                if login
                else ""
            )
            heading = (
                f'<a href="https://github.com/{escape(login, quote=True)}" target="_blank" rel="noopener">{escape(handle)}</a>'
                if handle.startswith("@") and login
                else escape(handle)
            )
            aff_html = f'<p class="team-affil">{escape(aff)}</p>' if aff else ""
            meta_html = f'<p class="team-meta">{escape(meta)}</p>' if meta else ""
            cards.append(
                '<li class="team-card">'
                f'<span class="team-avatar" data-initials="{escape(initials, quote=True)}">{avatar_img}</span>'
                f'<div class="team-info"><h3>{heading}</h3>{aff_html}{meta_html}</div>'
                "</li>"
            )
        team_html = '<ul class="team-grid" id="team-grid">\n' + "\n".join(cards) + "\n</ul>"
    else:
        team_html = '<div class="empty">No merged contributors yet. Be the first to propose or solve a problem.</div>'

    if institutions:
        inst_items = "".join(f'<li><span class="institution-name">{escape(name)}</span></li>' for name in institutions)
        inst_html = (
            '<section class="institutions" aria-labelledby="institutions-title">'
            '<div class="kicker">Joint effort</div>'
            '<h2 id="institutions-title">Participating Institutions</h2>'
            '<p class="institutions-desc">Proposed, formalized, and solved by contributors across institutions.</p>'
            f'<div class="institution-card"><ul class="institution-grid" id="institution-grid">{inst_items}</ul></div>'
            "</section>"
        )
    else:
        inst_html = ""

    rev = str(snap.get("revision", "unknown"))[:7]
    rendered = (
        CONTRIBUTORS_TEMPLATE.replace("__PROJECT_TITLE__", escape(PROJECT_TITLE))
        .replace("__TEAM_GRID__", team_html)
        .replace("__INSTITUTIONS__", inst_html)
        .replace("__REPO__", repo_url)
        .replace("__REV__", escape(rev))
        .replace("__CANARY__", escape(CANARY))
    )
    out_path = out_dir / "contributors.html"
    out_path.write_text(rendered, encoding="utf-8")
    return out_path
