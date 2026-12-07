"""Shared typography, navigation and leaderboard panel styles for the generated site."""

_INF_FULL = (
    "M53.6 105.5C53.6 82.3 70.8 65.1 91.5 65.1C121.6 65.1 134.5 145.9 164.6 145.9"
    "C185.2 145.9 202.4 128.7 202.4 105.5C202.4 82.3 185.2 65.1 164.6 65.1"
    "C134.5 65.1 121.6 145.9 91.5 145.9C70.8 145.9 53.6 128.7 53.6 105.5Z"
)
_INF_OVER = "M113.4 80.5C123.6 94.9 132.4 116.1 142.6 130.5"
_HEE_WORD = (
    "M85.2 176.9Q85.7 176.9 86.7 177.0Q89.4 177.1 90.3 177.1Q91.5 177.1 94.7 177.0Q95.4 176.9 95.8"
    "176.9L95.8 178.5L95.4 178.5Q93.9 178.5 93.3 179.2Q92.8 180.0 92.8 183.2L92.8 184.0L92.8"
    "187.8Q94.3 187.9 95.7 187.9Q97.1 187.9 98.5 187.9Q99.9 187.9 101.5 187.9Q103.2 187.9 105.2"
    "187.8L105.2 183.2Q105.2 180.0 104.6 179.2Q104.1 178.5 102.6 178.5L102.2 178.5L102.2 176.9Q103.9"
    "177.0 105.2 177.1Q106.6 177.1 107.6 177.1Q108.6 177.1 111.3 177.0Q112.2 176.9 112.8 176.9L112.8"
    "178.5Q112.7 178.5 112.5 178.5Q112.4 178.5 112.2 178.5Q110.8 178.5 110.3 179.4Q109.8 180.3 109.8"
    "183.4Q109.8 183.9 109.8 185.3Q109.8 186.7 109.8 187.5L109.8 191.2Q109.8 192.3 109.8 193.9Q109.8"
    "195.5 109.8 196.0Q109.8 198.8 110.3 199.6Q110.8 200.5 112.3 200.5Q112.5 200.5 112.7 200.4Q112.8"
    "200.4 112.9 200.4L112.9 202.0Q112.3 202.0 111.2 201.9Q108.5 201.8 107.6 201.8Q106.6 201.8 105.2"
    "201.8Q103.8 201.9 102.0 202.0L102.0 200.4Q102.1 200.4 102.3 200.4Q102.5 200.5 102.6 200.5Q104.1"
    "200.5 104.6 199.7Q105.2 198.9 105.2 195.6L105.2 194.3L105.2 190.5Q103.4 190.5 101.9 190.5Q100.4"
    "190.5 98.9 190.5Q96.4 190.5 95.2 190.5Q93.9 190.5 92.8 190.5L92.8 195.6Q92.8 198.9 93.3"
    "199.7Q93.8 200.5 95.3 200.5Q95.4 200.5 95.6 200.4Q95.9 200.4 96.0 200.4L96.0 202.0Q94.2 201.9"
    "92.7 201.8Q91.3 201.8 90.4 201.8Q89.5 201.8 86.7 201.9Q85.7 202.0 85.0 202.0L85.0 200.4Q85.2"
    "200.4 85.3 200.4Q85.4 200.5 85.7 200.5Q87.1 200.5 87.6 199.5Q88.1 198.6 88.1 195.5Q88.1 195.0"
    "88.1 193.6Q88.1 192.2 88.1 191.3L88.1 187.5Q88.1 186.5 88.1 185.0Q88.1 183.5 88.1 183.0Q88.1"
    "180.2 87.6 179.3Q87.1 178.5 85.8 178.5Q85.5 178.5 85.4 178.5Q85.3 178.5 85.2 178.5ZM120.4"
    "176.9Q123.3 177.0 125.9 177.1Q128.4 177.1 130.3 177.1Q133.5 177.1 135.8 177.1Q138.0 177.0 139.9"
    "176.9Q139.9 178.4 140.0 179.9Q140.1 181.4 140.3 182.9L138.8 183.1Q138.5 180.9 137.3 180.1Q136.1"
    "179.4 132.5 179.4Q131.8 179.4 130.8 179.4Q129.7 179.4 128.1 179.5Q128.1 181.8 128.0 183.9Q128.0"
    "186.0 128.0 188.0L128.5 188.0Q129.5 188.0 131.0 188.0Q132.6 188.0 133.1 188.0Q135.5 188.0 136.2"
    "187.6Q137.0 187.1 137.1 185.7L138.4 185.9Q138.4 186.7 138.3 188.1Q138.2 189.4 138.2 189.9Q138.2"
    "190.3 138.3 191.1Q138.3 191.8 138.4 192.9L136.9 193.0L136.9 192.8Q136.9 191.2 136.0 190.7Q135.1"
    "190.2 131.9 190.2L129.3 190.2L127.9 190.2L127.9 192.2Q127.9 193.8 128.0 195.4Q128.0 197.1 128.0"
    "199.3Q128.8 199.4 130.0 199.5Q131.2 199.6 132.6 199.6Q136.8 199.6 138.2 198.7Q139.6 197.8 140.4"
    "195.3L142.1 195.8Q141.5 197.5 141.1 199.0Q140.7 200.6 140.4 202.0Q136.2 201.9 133.8 201.8Q131.3"
    "201.8 129.4 201.8Q127.2 201.8 122.5 201.9Q120.8 202.0 120.0 202.0L120.0 200.5Q120.1 200.5 120.2"
    "200.5Q120.4 200.5 120.6 200.5Q122.1 200.5 122.6 199.6Q123.2 198.7 123.2 194.8L123.2 193.1L123.2"
    "191.5L123.2 187.5Q123.2 187.3 123.2 186.7Q123.3 184.6 123.3 183.8Q123.3 183.0 123.3 182.1Q123.2"
    "181.3 123.2 181.2Q123.2 179.7 122.7 179.1Q122.1 178.5 120.8 178.5L120.4 178.5ZM149.2 176.9Q152.2"
    "177.0 154.8 177.1Q157.3 177.1 159.2 177.1Q162.4 177.1 164.7 177.1Q166.9 177.0 168.8 176.9Q168.8"
    "178.4 168.9 179.9Q169.0 181.4 169.2 182.9L167.7 183.1Q167.4 180.9 166.2 180.1Q165.0 179.4 161.4"
    "179.4Q160.7 179.4 159.6 179.4Q158.6 179.4 157.0 179.5Q157.0 181.8 156.9 183.9Q156.9 186.0 156.9"
    "188.0L157.4 188.0Q158.4 188.0 159.9 188.0Q161.4 188.0 162.0 188.0Q164.4 188.0 165.1 187.6Q165.9"
    "187.1 165.9 185.7L167.2 185.9Q167.2 186.7 167.2 188.1Q167.1 189.4 167.1 189.9Q167.1 190.3 167.2"
    "191.1Q167.2 191.8 167.2 192.9L165.8 193.0L165.8 192.8Q165.8 191.2 164.9 190.7Q164.0 190.2 160.8"
    "190.2L158.2 190.2L156.8 190.2L156.8 192.2Q156.8 193.8 156.9 195.4Q156.9 197.1 156.9 199.3Q157.7"
    "199.4 158.9 199.5Q160.1 199.6 161.5 199.6Q165.7 199.6 167.1 198.7Q168.5 197.8 169.3 195.3L171.0"
    "195.8Q170.4 197.5 170.0 199.0Q169.5 200.6 169.3 202.0Q165.1 201.9 162.7 201.8Q160.2 201.8 158.3"
    "201.8Q156.1 201.8 151.4 201.9Q149.7 202.0 148.9 202.0L148.9 200.5Q149.0 200.5 149.1 200.5Q149.3"
    "200.5 149.5 200.5Q151.0 200.5 151.5 199.6Q152.1 198.7 152.1 194.8L152.1 193.1L152.1 191.5L152.1"
    "187.5Q152.1 187.3 152.1 186.7Q152.2 184.6 152.2 183.8Q152.2 183.0 152.1 182.1Q152.1 181.3 152.1"
    "181.2Q152.1 179.7 151.6 179.1Q151.0 178.5 149.7 178.5L149.2 178.5Z"
)

LOGO_SVG = (
    '<svg viewBox="0 0 256 256" aria-hidden="true">'
    '<rect width="256" height="256" rx="48" fill="#121211"/>'
    f'<path d="{_INF_FULL}" fill="none" stroke="#ffffff" stroke-width="19.6" stroke-linecap="round"/>'
    f'<path d="{_INF_OVER}" fill="none" stroke="#121211" stroke-width="23.4"/>'
    f'<path d="{_INF_OVER}" fill="none" stroke="#ffffff" stroke-width="19.6" stroke-linecap="round"/>'
    '<line x1="68" y1="168.5" x2="188" y2="168.5" stroke="#ffffff" stroke-width="1.8" stroke-opacity="0.28"/>'
    f'<path d="{_HEE_WORD}" fill="#ffffff"/>'
    "</svg>"
)

FAVICON_TAGS = (
    '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 256 256\'%3E'
    "%3Crect width='256' height='256' rx='48' fill='%23121211'/%3E"
    f"%3Cpath d='{_INF_FULL}' fill='none' stroke='white' stroke-width='19.6' stroke-linecap='round'/%3E"
    f"%3Cpath d='{_INF_OVER}' fill='none' stroke='%23121211' stroke-width='23.4'/%3E"
    f"%3Cpath d='{_INF_OVER}' fill='none' stroke='white' stroke-width='19.6' stroke-linecap='round'/%3E"
    "%3Cline x1='68' y1='168.5' x2='188' y2='168.5' stroke='white' stroke-width='1.8' stroke-opacity='0.28'/%3E"
    f"%3Cpath d='{_HEE_WORD}' fill='white'/%3E"
    '%3C/svg%3E" />\n'
    '<link rel="apple-touch-icon" href="https://halley-lab.github.io/brand/hee-logo-dark.png" />'
)

SITE_CSS = """
  :root {
    --forest: #123e38; --mint: #c2eed7; --sage: #559c80;
    --indigo: #413d67; --lilac: #ddd7ff; --violet: #9b8bce;
    --bg: #ffffff; --card: #ffffff; --surface: #f7f7f5; --chip: #f1f0ed;
    --border: #e6e4df; --border-strong: #d3d0c9;
    --text: #1b1b1a; --muted: #43413d; --subtle: #686560; --faint: #9a968e;
    --accent: #1f4f8a; --accent-soft: #edf2f9; --accent-line: #c6d5e8;
    --term-bg: #1b1b1a; --term-text: #ecebe7; --term-dim: #8f8c85;
    --sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    --serif: "Iowan Old Style", "Source Serif Pro", "Source Serif 4", Charter, Georgia, serif;
    --mono: ui-monospace, SFMono-Regular, "SF Mono", "JetBrains Mono", Menlo, Consolas, monospace;
    color-scheme: light;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #121211; --card: #121211; --surface: #1a1a18; --chip: #232320;
      --border: #2b2a27; --border-strong: #3b3a36;
      --text: #ecebe7; --muted: #c6c3bc; --subtle: #9c9990; --faint: #6f6c65;
      --accent: #93b4dc; --accent-soft: #19212c; --accent-line: #2e4058;
      --term-bg: #0c0c0b; --term-text: #ecebe7; --term-dim: #7b7871;
      color-scheme: dark;
    }
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html { scroll-behavior: smooth; }
  body { background: var(--bg); color: var(--text); font-family: var(--sans); font-size: 14px; line-height: 1.6; -webkit-font-smoothing: antialiased; }
  a { color: inherit; text-decoration: none; }
  a.link { color: var(--accent); }
  a.link:hover { text-decoration: underline; text-underline-offset: 2px; }
  code, .mono { font-family: var(--mono); }
  code { font-size: 0.88em; background: var(--chip); padding: 1px 5px; border-radius: 4px; }
  button { font: inherit; color: inherit; background: none; border: 0; cursor: pointer; }
  :focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; border-radius: 4px; }
  svg.i { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; flex: none; }

  /* Nav */
  .nav { position: sticky; top: 0; z-index: 30; background: color-mix(in srgb, var(--bg) 92%, transparent); backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px); border-bottom: 1px solid var(--border); }
  .nav-inner { max-width: 1080px; margin: 0 auto; padding: 12px 24px; display: flex; justify-content: space-between; align-items: center; gap: 16px; }
  .brand { display: flex; align-items: center; gap: 10px; font-family: var(--serif); font-weight: 600; font-size: 16px; white-space: nowrap; }
  .logo { width: 30px; height: 30px; border-radius: 6px; overflow: hidden; border: 1px solid var(--border); display: block; flex: none; }
  .logo svg { width: 100%; height: 100%; display: block; }
  .nav-links { display: flex; align-items: center; gap: 2px; font-size: 13.5px; color: var(--subtle); }
  .nav-links a { padding: 6px 10px; border-radius: 6px; }
  .nav-links a:hover { color: var(--text); }
  .nav-links a.gh { margin-left: 8px; border: 1px solid var(--border); color: var(--text); display: inline-flex; align-items: center; gap: 6px; }
  .nav-links a.gh svg { width: 15px; height: 15px; fill: currentColor; }
  @media (max-width: 720px) { .nav-links .hide-sm { display: none; } .brand-name { display: none; } }

  .panel { --ink: var(--forest); --signal: var(--mint); --bar: var(--sage); min-width: 0; background: var(--card); border: 1px solid var(--border-strong); border-radius: 9px; overflow: hidden; }
  .panel.violet { --ink: var(--indigo); --signal: var(--lilac); --bar: var(--violet); }
  .panel-header { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 16px 18px; color: white; background: var(--ink); }
  .panel-header h3 { font: 600 clamp(18px, 2vw, 24px)/1.2 var(--serif); }
  .panel-header p { color: #e3e8e5; font-size: 12px; margin-top: 3px; }
  .panel-value { display: grid; justify-items: end; color: var(--signal); font: 500 32px/1 var(--serif); font-variant-numeric: lining-nums tabular-nums; }
  .panel-value small { font: 10px/1.5 var(--mono); white-space: nowrap; }
  .nav-links a[aria-current="page"] { color: var(--text); background: var(--chip); }
  @media (max-width: 720px) { .nav-links a { padding-left: 6px; padding-right: 6px; } .nav-inner { padding-inline: 16px; } }
  @media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }
"""
