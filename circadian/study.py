"""HTML for `circadian replicate`: headline, pre-registration, per-repo tables and forest plots."""

from __future__ import annotations

import html
import math
from datetime import datetime

from .meta import MIN_WINDOW_COMMITS
from .report import pct, scroll_table

AXIS_LO, AXIS_HI = 0.2, 5.0  # forest plot x range (log scale); ticks sit at 0.25, 0.5, 1, 2, 4
TICKS = (0.25, 0.5, 1, 2, 4)

CSS = """
:root{--surface:#ffffff;--text-primary:#191919;--text-secondary:#666666;--grid:#e6e6e6;--accent:#257de0;}
@media (prefers-color-scheme: dark){:root{--surface:#191919;--text-primary:#efefef;--text-secondary:#9c9c9c;--grid:#333;--accent:#6aabf1;}}
body{margin:0;background:var(--surface);color:var(--text-primary);overflow-wrap:anywhere;font:16px/1.5 -apple-system,system-ui,Segoe UI,sans-serif}
main{max-width:900px;margin:0 auto;padding:40px 24px 80px}
h1{font-size:30px;margin:0 0 4px} h2{font-size:20px;margin:40px 0 4px}
.sub{color:var(--text-secondary);margin:0 0 16px}
.lead{font-size:21px;margin:24px 0}
table{overflow-wrap:normal;border-collapse:collapse;width:100%;font-size:15px} th,td{padding:8px 10px;border-bottom:1px solid var(--grid);text-align:left}
th{color:var(--text-secondary);font-weight:500} .n{text-align:right;font-variant-numeric:tabular-nums}
pre{white-space:pre-wrap;border:1px solid var(--grid);padding:12px 16px;border-radius:6px;font-size:14px}
.forest{min-width:660px;width:100%;height:auto} .forest text{font-size:13px;fill:var(--text-primary)} .forest .dim{fill:var(--text-secondary)}
.caveat{border-left:3px solid var(--grid);padding:4px 16px;color:var(--text-secondary);font-size:14px}
"""


def _x(v: float, left: float, width: float) -> float:
    v = min(max(v, AXIS_LO), AXIS_HI)
    return left + width * (math.log(v) - math.log(AXIS_LO)) / (math.log(AXIS_HI) - math.log(AXIS_LO))


def _num(x: float | None) -> str:
    return "-" if x is None else f"{x:.2f}"


def _rr_text(r: dict) -> str:
    if r.get("rr") is None:
        return "-"
    return f"{r['rr']:.2f} [{r['low']:.2f}, {r['high']:.2f}]" + (" (corrected)" if r.get("corrected") else "")


def forest_svg(win_name: str, pooled: dict, rows: list[dict]) -> str:
    """One row per pooled-eligible repo, plus the random-effects diamond. Log x axis, line at 1."""
    use = [r for r in rows if r["eligible"]]
    if not use:
        return "<p class=sub>No repo has enough commits in this window to draw a plot.</p>"
    w, left, pw, top, rh = 760, 200, 330, 16, 28
    n = len(use) + (1 if pooled["pooled"] else 0)
    h = top + n * rh + 56
    bottom = top + n * rh + 8
    p = [f'<svg viewBox="0 0 {w} {h}" role="img" class="forest" aria-label="Forest plot: rate ratio per repo for '
         f'{html.escape(win_name)} commits against other hours, log scale">']
    for t in TICKS:
        x = _x(t, left, pw)
        p.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{bottom}" stroke="var(--grid)"/>'
                 f'<text x="{x:.1f}" y="{bottom + 18}" text-anchor="middle" class="dim">{t:g}</text>')
    x1 = _x(1, left, pw)
    p.append(f'<line x1="{x1:.1f}" y1="{top}" x2="{x1:.1f}" y2="{bottom}" stroke="var(--text-primary)" '
             f'stroke-width="1.5"><title>1 = no difference</title></line>')
    p.append(f'<text x="{left + pw / 2:.1f}" y="{bottom + 40}" text-anchor="middle" class="dim">'
             f'rate ratio (log scale): left of 1 = safer, right of 1 = riskier</text>')
    for i, r in enumerate(use):
        y = top + i * rh + rh / 2
        lo, hi, c = (_x(r[k], left, pw) for k in ("low", "high", "rr"))
        p.append(f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end">{html.escape(r["repo"][:28])}</text>'
                 f'<line x1="{lo:.1f}" y1="{y:.1f}" x2="{hi:.1f}" y2="{y:.1f}" stroke="var(--accent)" stroke-width="2"/>'
                 f'<circle cx="{c:.1f}" cy="{y:.1f}" r="4.5" fill="var(--accent)"><title>{html.escape(_rr_text(r))}</title></circle>'
                 f'<text x="{left + pw + 16}" y="{y + 4:.1f}" class="dim">{html.escape(_rr_text(r))}</text>')
    if pooled["pooled"]:
        y = top + len(use) * rh + rh / 2
        d = pooled["random"]
        lo, hi, c = (_x(d[k], left, pw) for k in ("low", "high", "rr"))
        p.append(f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end" font-weight="600">Pooled (random effects)</text>'
                 f'<polygon points="{lo:.1f},{y:.1f} {c:.1f},{y - 9:.1f} {hi:.1f},{y:.1f} {c:.1f},{y + 9:.1f}" '
                 f'fill="var(--text-primary)"><title>{d["rr"]:.2f} [{d["low"]:.2f}, {d["high"]:.2f}]</title></polygon>'
                 f'<text x="{left + pw + 16}" y="{y + 4:.1f}" class="dim">{d["rr"]:.2f} [{d["low"]:.2f}, {d["high"]:.2f}]</text>')
    p.append("</svg>")
    return "".join(p)


def headline(win_name: str, pooled: dict) -> str:
    if not pooled["pooled"]:
        return (f"Not enough repos to pool: at least 2 repos need {MIN_WINDOW_COMMITS}+ commits in the {html.escape(win_name)} window "
                f"({pooled['n_repos']} so far).")
    d, f = pooled["random"], pooled["fixed"]
    text = (f"Random effects estimate. Across {pooled['n_repos']} repos, {html.escape(win_name)} commits later needed a fix {d['rr']:.2f} times "
            f"as often as other hours (95% range {d['low']:.2f}-{d['high']:.2f}).")
    if d["low"] <= 1 <= d["high"]:
        text += " The range includes 1, so this is not a clear difference."
    return text


def _repo_table(rows: list[dict], win_name: str) -> str:
    if not rows:
        return "<p class=sub>None.</p>"
    body = []
    for r in rows:
        body.append(
            f"<tr><td>{html.escape(r['repo'])}</td><td class=n>{r['commits']}</td><td class=n>{r['window_commits']}</td>"
            f"<td class=n>{pct(r['window_rate']) if r['window_rate'] is not None else '-'}</td>"
            f"<td class=n>{pct(r['other_rate']) if r['other_rate'] is not None else '-'}</td>"
            f"<td class=n>{html.escape(_rr_text(r))}</td><td>{html.escape(r['verdict'])}</td></tr>")
    return scroll_table("<table><thead><tr><th>Repo</th><th class=n>Commits</th><th class=n>Window commits</th>"
            "<th class=n>Window rate</th><th class=n>Other-hours rate</th><th class=n>Rate ratio [95% range]</th>"
            "<th>Verdict</th></tr></thead><tbody>" + "".join(body) + "</tbody></table>", win_name)


def _pool_text(pooled: dict) -> str:
    if not pooled["pooled"]:
        return "<p class=sub>Not enough repos to pool.</p>"
    d, f = pooled["random"], pooled["fixed"]
    return (f"<p class=sub>Random effects (used in the headline): {d['rr']:.2f} [{d['low']:.2f}, {d['high']:.2f}]. "
            f"Fixed effect, shown beside it: {f['rr']:.2f} [{f['low']:.2f}, {f['high']:.2f}]. "
            f"Cochran's Q = {pooled['q']:.2f} on {pooled['df']} degrees of freedom; "
            f"I&sup2; = {pooled['i2']:.0f}% (how much of the spread between repos is more than chance).</p>")


def render_study(result: dict, title: str, prereg_text: str | None = None) -> str:
    sections = []
    for key in ("primary", "secondary"):
        w = result["windows"][key]
        name = html.escape(w["name"])
        hours = ", ".join(f"{h:02d}:00" for h in w["hours"])
        pilot = ""
        if w["pilot"]:
            pilot = f"<h3>Pilot (not pooled)</h3><p class=sub>Shown for reference. These repos are never in the pool.</p>{_repo_table(w['pilot'], w['name'])}"
        head = (f"<p class=lead>{headline(w['name'], w['pooled'])}</p>" if key == "primary" else
                f"<p>{headline(w['name'], w['pooled'])}</p>")
        sections.append(
            f"<h2>{key.capitalize()} window: {name}</h2>"
            f"<p class=sub>Hours {html.escape(hours)} by recorded author time, against all other hours.</p>"
            f"{head}{_pool_text(w['pooled'])}{_repo_table(w['repos'], w['name'])}"
            f'<div tabindex="0" role="region" aria-label="Plot for {name}" style="overflow-x:auto">'
            f"{forest_svg(w['name'], w['pooled'], w['repos'])}</div>{pilot}")
    prereg = ""
    if prereg_text is not None:
        prereg = ("<h2>Pre-registration</h2><p class=sub>Supplied notes, timing unverified.</p>"
                  f"<pre>{html.escape(prereg_text)}</pre>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{CSS}</style></head><body><main>
<h1>{html.escape(title)}</h1>
<p class=sub>Here “needed a fix” means a traced link to a possible fix. “Riskier” and “safer” describe link rates only.</p>
<p class=sub>Generated {datetime.now().strftime('%b %d, %Y %H:%M')}. Each repo is compared with itself (window hours against its other hours), then the repos are pooled. Repos with fewer than {result['min_window_commits']} commits in a window are shown but left out of the pool.</p>
{prereg}
{''.join(sections)}
<h2>What this does and doesn't mean</h2>
<div class=caveat>
<p>The rate ratio is how many times as often a commit from the window later needed a fix, compared with a commit from the other hours of the same repo. 1 means no difference. A row marked "corrected" had a zero or a 100% count, so half a commit was added to each count before computing it.</p>
<p>The pooled range is wide when repos disagree. The headline uses the random-effects result, which allows each repo its own true ratio. I&sup2; near 0% means the repos agree about as much as chance allows.</p>
<p>"Later needed a fix" is a guess made with git blame (the SZZ method). This shows a pattern, not a cause.</p>
</div>
</main></body></html>"""
