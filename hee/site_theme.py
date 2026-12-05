"""Shared typography, navigation and leaderboard panel styles for the generated site."""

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
  .logo { width: 24px; height: 24px; border-radius: 5px; background: var(--text); display: grid; place-items: center; }
  .logo svg { width: 17px; height: 17px; fill: none; stroke: var(--bg); stroke-width: 2.2; stroke-linecap: round; }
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
