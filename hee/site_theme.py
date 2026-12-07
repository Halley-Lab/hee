"""Shared typography, navigation and leaderboard panel styles for the generated site."""

_INF_FULL = (
    "M54.5 106.5C54.5 83.6 71.5 66.6 91.9 66.6C121.6 66.6 134.4 146.5 164.1 146.5"
    "C184.5 146.5 201.5 129.5 201.5 106.5C201.5 83.6 184.5 66.6 164.1 66.6"
    "C134.4 66.6 121.6 146.5 91.9 146.5C71.5 146.5 54.5 129.5 54.5 106.5Z"
)
_INF_OVER = "M113.6 81.8C123.7 96.0 132.3 117.0 142.4 131.2"
_HEE_WORD = (
    "M83.5 174.0Q84.0 174.0 85.0 174.1Q87.9 174.2 88.9 174.2Q90.2 174.2 93.5 174.1Q94.2 174.0 94."
    "6 174.0L94.6 175.7L94.2 175.7Q92.6 175.7 92.0 176.5Q91.5 177.3 91.5 180.6L91.5 181.5L91.5 18"
    "5.5Q93.0 185.6 94.6 185.6Q96.1 185.6 97.6 185.6Q99.0 185.6 100.7 185.6Q102.4 185.6 104.5 185"
    ".5L104.5 180.6Q104.5 177.3 104.0 176.5Q103.4 175.7 101.8 175.7L101.4 175.7L101.4 174.0Q103.2"
    " 174.1 104.6 174.2Q106.0 174.2 107.1 174.2Q108.2 174.2 111.0 174.1Q112.0 174.0 112.6 174.0L1"
    "12.6 175.7Q112.5 175.7 112.3 175.7Q112.2 175.7 112.0 175.7Q110.5 175.7 110.0 176.6Q109.5 177"
    ".6 109.5 180.9Q109.5 181.4 109.5 182.9Q109.5 184.3 109.5 185.2L109.5 189.1Q109.5 190.3 109.5"
    " 191.9Q109.5 193.6 109.5 194.2Q109.5 197.1 110.0 198.0Q110.5 198.9 112.0 198.9Q112.3 198.9 1"
    "12.5 198.9Q112.6 198.8 112.7 198.8L112.7 200.5Q112.1 200.5 110.9 200.4Q108.0 200.3 107.1 200"
    ".3Q106.0 200.3 104.6 200.3Q103.1 200.4 101.2 200.5L101.2 198.8Q101.3 198.8 101.5 198.8Q101.8"
    " 198.9 101.8 198.9Q103.4 198.9 104.0 198.0Q104.5 197.2 104.5 193.7L104.5 192.3L104.5 188.4Q1"
    "02.7 188.3 101.1 188.3Q99.5 188.3 98.0 188.3Q95.3 188.3 94.0 188.3Q92.6 188.3 91.5 188.4L91."
    "5 193.7Q91.5 197.2 92.0 198.0Q92.6 198.9 94.2 198.9Q94.3 198.9 94.5 198.8Q94.7 198.8 94.9 19"
    "8.8L94.9 200.5Q92.9 200.4 91.4 200.3Q90.0 200.3 88.9 200.3Q88.0 200.3 85.1 200.4Q84.0 200.5 "
    "83.3 200.5L83.3 198.8Q83.4 198.8 83.6 198.9Q83.7 198.9 84.0 198.9Q85.5 198.9 86.1 197.9Q86.6"
    " 196.9 86.6 193.7Q86.6 193.1 86.6 191.6Q86.5 190.1 86.5 189.2L86.5 185.2Q86.5 184.2 86.6 182"
    ".6Q86.6 181.0 86.6 180.4Q86.6 177.5 86.0 176.6Q85.5 175.7 84.1 175.7Q83.8 175.7 83.7 175.7Q8"
    "3.6 175.7 83.5 175.7ZM119.9 174.0Q123.1 174.1 125.8 174.2Q128.4 174.2 130.4 174.2Q133.8 174."
    "2 136.2 174.2Q138.5 174.1 140.6 174.0Q140.6 175.6 140.7 177.2Q140.8 178.7 141.0 180.3L139.4 "
    "180.6Q139.1 178.2 137.8 177.4Q136.6 176.6 132.7 176.6Q132.0 176.6 130.9 176.6Q129.8 176.7 12"
    "8.1 176.7Q128.1 179.2 128.0 181.4Q128.0 183.7 128.0 185.7L128.5 185.7Q129.6 185.7 131.2 185."
    "7Q132.8 185.7 133.3 185.7Q135.9 185.7 136.7 185.2Q137.5 184.7 137.6 183.3L138.9 183.5Q138.9 "
    "184.4 138.9 185.8Q138.8 187.2 138.8 187.7Q138.8 188.2 138.8 189.0Q138.9 189.8 138.9 190.9L13"
    "7.4 191.0L137.4 190.7Q137.4 189.1 136.5 188.6Q135.5 188.0 132.1 188.0L129.4 188.0L127.9 188."
    "0L127.9 190.2Q127.9 191.8 128.0 193.6Q128.0 195.3 128.0 197.7Q128.9 197.8 130.1 197.9Q131.4 "
    "197.9 132.8 197.9Q137.3 197.9 138.8 197.0Q140.2 196.1 141.1 193.4L142.8 194.0Q142.2 195.8 14"
    "1.8 197.4Q141.4 199.0 141.1 200.5Q136.7 200.4 134.1 200.3Q131.5 200.2 129.5 200.2Q127.2 200."
    "2 122.2 200.4Q120.4 200.5 119.6 200.5L119.6 198.9Q119.7 198.9 119.8 198.9Q119.9 198.9 120.2 "
    "198.9Q121.8 198.9 122.3 197.9Q122.9 197.0 122.9 192.9L122.9 191.1L122.9 189.4L122.9 185.2Q12"
    "2.9 185.0 123.0 184.4Q123.0 182.1 123.0 181.3Q123.0 180.4 123.0 179.5Q123.0 178.6 123.0 178."
    "5Q123.0 176.9 122.4 176.3Q121.8 175.7 120.4 175.7L119.9 175.7ZM149.8 174.0Q152.9 174.1 155.6"
    " 174.2Q158.3 174.2 160.3 174.2Q163.7 174.2 166.0 174.2Q168.4 174.1 170.4 174.0Q170.4 175.6 1"
    "70.6 177.2Q170.7 178.7 170.9 180.3L169.2 180.6Q168.9 178.2 167.7 177.4Q166.4 176.6 162.6 176"
    ".6Q161.9 176.6 160.7 176.6Q159.6 176.7 158.0 176.7Q157.9 179.2 157.9 181.4Q157.9 183.7 157.8"
    " 185.7L158.4 185.7Q159.4 185.7 161.0 185.7Q162.6 185.7 163.2 185.7Q165.7 185.7 166.5 185.2Q1"
    "67.3 184.7 167.4 183.3L168.8 183.5Q168.8 184.4 168.7 185.8Q168.7 187.2 168.7 187.7Q168.7 188"
    ".2 168.7 189.0Q168.7 189.8 168.8 190.9L167.2 191.0L167.2 190.7Q167.2 189.1 166.3 188.6Q165.4"
    " 188.0 162.0 188.0L159.2 188.0L157.8 188.0L157.8 190.2Q157.8 191.8 157.8 193.6Q157.8 195.3 1"
    "57.9 197.7Q158.7 197.8 159.9 197.9Q161.2 197.9 162.7 197.9Q167.1 197.9 168.6 197.0Q170.1 196"
    ".1 171.0 193.4L172.7 194.0Q172.1 195.8 171.6 197.4Q171.2 199.0 170.9 200.5Q166.5 200.4 163.9"
    " 200.3Q161.3 200.2 159.3 200.2Q157.0 200.2 152.0 200.4Q150.3 200.5 149.4 200.5L149.4 198.9Q1"
    "49.5 198.9 149.7 198.9Q149.8 198.9 150.1 198.9Q151.6 198.9 152.2 197.9Q152.7 197.0 152.7 192"
    ".9L152.7 191.1L152.7 189.4L152.8 185.2Q152.8 185.0 152.8 184.4Q152.9 182.1 152.9 181.3Q152.9"
    " 180.4 152.8 179.5Q152.8 178.6 152.8 178.5Q152.8 176.9 152.2 176.3Q151.6 175.7 150.2 175.7L1"
    "49.8 175.7Z"
)
LOGO_SVG = (
    '<svg viewBox="0 0 256 256" aria-hidden="true">'
    '<rect width="256" height="256" rx="48" fill="#121211"/>'
    f'<path d="{_INF_FULL}" fill="none" stroke="#ffffff" stroke-width="19.6" stroke-linecap="round"/>'
    f'<path d="{_INF_OVER}" fill="none" stroke="#121211" stroke-width="23.4"/>'
    f'<path d="{_INF_OVER}" fill="none" stroke="#ffffff" stroke-width="19.6" stroke-linecap="round"/>'
    f'<path d="{_HEE_WORD}" fill="#ffffff" stroke="#ffffff" stroke-width="1.3" stroke-linejoin="miter" stroke-miterlimit="2.5" paint-order="stroke fill"/>'
    "</svg>"
)

FAVICON_TAGS = (
    '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 256 256\'%3E'
    "%3Crect width='256' height='256' rx='48' fill='%23121211'/%3E"
    f"%3Cpath d='{_INF_FULL}' fill='none' stroke='white' stroke-width='19.6' stroke-linecap='round'/%3E"
    f"%3Cpath d='{_INF_OVER}' fill='none' stroke='%23121211' stroke-width='23.4'/%3E"
    f"%3Cpath d='{_INF_OVER}' fill='none' stroke='white' stroke-width='19.6' stroke-linecap='round'/%3E"
    f"%3Cpath d='{_HEE_WORD}' fill='white' stroke='white' stroke-width='1.3' stroke-linejoin='miter' stroke-miterlimit='2.5' paint-order='stroke fill'/%3E"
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
