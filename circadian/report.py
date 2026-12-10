"""Write a single self-contained HTML report with a 24-hour clock chart."""

from __future__ import annotations

import html
import math
from datetime import datetime

from .stats import Profile

# Sequential blue ramp (light -> dark), from the dataviz reference palette.
WEDGE = "#4a9cf0"
VERDICT_STYLE = {
    "riskier than usual": ("#dc3c3d", "▲"),
    "safer than usual": ("#0aac23", "▼"),
    "not clearly different": ("#9c9c9c", "●"),
    "too little data": ("#9c9c9c", "○"),
}
MIN_COMMITS = 20


def pct(x: float) -> str:
    return f"{100 * x:.0f}%" if x >= 0.1 else f"{100 * x:.1f}%"


def plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def overall_verdict(profile: Profile) -> str:
    """Short verdict for the clock centre, from the same block verdicts the headline uses."""
    if not profile.total:
        return ""
    vs = [(b, b.verdict(profile.baseline, MIN_COMMITS)) for b in profile.blocks]
    risky = [b for b, v in vs if v == "riskier than usual"]
    if risky:
        return f"Riskier: {max(risky, key=lambda b: b.rate).label}"
    safer = [b for b, v in vs if v == "safer than usual"]
    if safer:
        return f"Safer: {min(safer, key=lambda b: b.rate).label}"
    return "No riskier block"


def _hour_label(h: int) -> str:
    if h == 0:
        return "12a"
    if h == 12:
        return "12p"
    return f"{h % 12}{'a' if h < 12 else 'p'}"


def clock_svg(profile: Profile, size: int = 460) -> str:
    """Radial bar chart: one wedge per hour, length = share of commits that later needed a fix."""
    cx = cy = size / 2
    inner, outer = 62, size / 2 - 40
    usable = [b.rate for b in profile.hours if b.commits >= MIN_COMMITS]
    top = max(usable + [profile.baseline * 1.5, 0.01])

    cap = max(2 * MIN_COMMITS, 0.5 * max((b.commits for b in profile.hours), default=0))  # commits for full colour

    def radius(rate: float) -> float:
        return inner + (outer - inner) * min(rate / top, 1.0)

    def point(r: float, angle: float) -> tuple[float, float]:
        return cx + r * math.sin(angle), cy - r * math.cos(angle)

    parts = [f'<svg viewBox="0 0 {size} {size}" role="img" class="clock" '
             f'aria-label="24-hour clock: share of commits per hour that later needed a fix">']
    # hatch for thin-data hours
    parts.append('<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" '
                 'patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" '
                 'stroke="var(--text-secondary)" stroke-width="1.2"/></pattern></defs>')
    # faint guide ring at the outer edge
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{outer}" fill="none" stroke="var(--grid)" stroke-width="1"/>')
    gap = math.radians(1.2)  # 2px-ish surface gap between wedges
    for h, b in enumerate(profile.hours):
        a0 = math.radians(h * 15) + gap
        a1 = math.radians((h + 1) * 15) - gap
        r = radius(b.rate) if b.commits else inner + 2
        thin = b.commits < MIN_COMMITS
        if thin:
            fill = "url(#hatch)"
        else:
            fill = WEDGE  # one colour: length shows the share, brightness shows how much data is behind it
        fade = 1.0 if thin else 0.25 + 0.75 * min(b.commits / cap, 1.0)  # fewer commits, fainter wedge
        x0, y0 = point(inner, a0)
        x1, y1 = point(r, a0)
        x2, y2 = point(r, a1)
        x3, y3 = point(inner, a1)
        d = (f"M{x0:.1f},{y0:.1f} L{x1:.1f},{y1:.1f} A{r:.1f},{r:.1f} 0 0 1 {x2:.1f},{y2:.1f} "
             f"L{x3:.1f},{y3:.1f} A{inner},{inner} 0 0 0 {x0:.1f},{y0:.1f} Z")
        lo, hi = b.interval()
        tip = (f"{_hour_label(h)}-{_hour_label((h + 1) % 24)}: {b.needed_fix} of {b.commits} commits later needed a fix "
               f"({pct(b.rate)}; 95% range {pct(lo)}-{pct(hi)})" + (" - too little data" if thin else
               ". Single hours are noisy; the verdicts use 4-hour blocks."))
        parts.append(f'<path class="wedge" d="{d}" fill="{fill}" fill-opacity="{fade:.2f}" stroke="var(--surface)" stroke-width="1">'
                     f'<title>{html.escape(tip)}</title></path>')
    # outer ring: one arc per 4-hour block, coloured by its verdict (the verdicts the headline uses)
    ring = outer + 6
    for i, bl in enumerate(profile.blocks):
        v = bl.verdict(profile.baseline, MIN_COMMITS)
        color = VERDICT_STYLE[v][0]
        a0, a1 = math.radians(i * 60) + gap * 2, math.radians((i + 1) * 60) - gap * 2
        x0, y0 = point(ring, a0)
        x1, y1 = point(ring, a1)
        strong = v in ("riskier than usual", "safer than usual")
        parts.append(f'<path d="M{x0:.1f},{y0:.1f} A{ring:.1f},{ring:.1f} 0 0 1 {x1:.1f},{y1:.1f}" fill="none" '
                     f'stroke="{color}" stroke-width="{5 if strong else 2}" stroke-linecap="round"'
                     f'{"" if strong else " opacity=.6"}><title>{html.escape(bl.label)}: {v}</title></path>')
    # baseline ring
    rb = radius(profile.baseline)
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{rb:.1f}" fill="none" stroke="var(--text-primary)" '
                 f'stroke-width="1.5" stroke-dasharray="4 4"><title>Repo average: {pct(profile.baseline)}</title></circle>')
    # hour labels every 3 hours
    for h in range(0, 24, 3):
        x, y = point(outer + 18, math.radians(h * 15))
        parts.append(f'<text x="{x:.1f}" y="{y:.1f}" class="hl" text-anchor="middle" dominant-baseline="middle">'
                     f'{_hour_label(h)}</text>')
    verdict = overall_verdict(profile)
    if verdict:
        head, _, tail = verdict.partition(": ")
        lines = [head + ":", tail] if tail else [verdict]
        tspans = "".join(f'<tspan x="{cx}" dy="{0 if i == 0 else 14}">{html.escape(t)}</tspan>' for i, t in enumerate(lines))
        parts.append(f'<text x="{cx}" y="{cy - 30 if tail else cy - 22}" class="cv" text-anchor="middle" '
                     f'aria-label="{html.escape(verdict)}">{tspans}</text>')
    parts.append(f'<text x="{cx}" y="{cy + 18}" class="cbig" text-anchor="middle">{pct(profile.baseline)}</text>')
    parts.append(f'<text x="{cx}" y="{cy + 36}" class="csmall" text-anchor="middle">average</text>')
    parts.append("</svg>")
    return "".join(parts)


def _explain(expected: float, b, baseline: float, what: str, cause: str) -> str:
    """Compare this block's share with what `what` alone predicts. Two rates side by side, no causal split."""
    if not expected or not b.commits:
        return ""
    exp = expected / b.commits
    gap = b.rate - baseline
    if abs(gap) < 1e-9:
        return ""
    both = f" {what[0].upper() + what[1:]} alone would predict {pct(exp)},"
    if (exp - baseline) / gap > 0.1:
        return both + f" so {cause} may explain part of it."
    return both + f" so {cause} does not seem to explain it."


def size_note(b, baseline: float) -> str:
    return _explain(b.expected, b, baseline, "commit size", "commit size")


def who_note(b, baseline: float) -> str:
    return _explain(b.expected_who, b, baseline, "the same people's own averages", "who made them")


def hour_note(profile: Profile) -> str:
    """Check every usable hour (20+ commits) against the fact that 24 hours are compared at once."""
    from .stats import adjusted_interval

    usable = [(h, b) for h, b in enumerate(profile.hours) if b.commits >= MIN_COMMITS]
    if not usable or not profile.total:
        return ""

    def span(h: int) -> str:
        return f"{_hour_label(h)}-{_hour_label((h + 1) % 24)}"

    passing = []
    for h, b in usable:
        lo, hi = adjusted_interval(b.needed_fix, b.commits, 24)
        if lo > profile.baseline:
            passing.append((lo, hi, h, b))
    if passing:
        passing.sort(key=lambda x: -x[0])  # best-supported first: highest adjusted low bound
        _, _, h, b = passing[0]
        blk = profile.block_for_hour(h)
        text = (f"One single hour does stand out: <b>{span(h)}</b>, where {pct(b.rate)} of {b.commits} commits later "
                f"needed a fix, even after allowing for 24 hours being compared at once. Its block ({blk.label}) "
                f"is {blk.verdict(profile.baseline, MIN_COMMITS)}, so treat it as a lead to check.")
        if len(passing) > 1:
            more = ", ".join(f"{span(hh)} ({pct(bb.rate)} of {bb.commits})" for _, _, hh, bb in passing[1:4])
            text = text.replace("One single hour does stand out", f"{len(passing)} single hours stand out; the best supported is",
                                1)
            text += f" Also clear of chance: {more}{', and more' if len(passing) > 4 else ''}."
        return text
    h, b = max(usable, key=lambda x: x[1].rate)
    return (f"The tallest single hour, {span(h)} ({pct(b.rate)} of {b.commits} commits), is within what chance gives "
            "when 24 hours are compared at once, and so is every other hour, so read the 4-hour blocks (outer ring) instead.")


def headline(profile: Profile) -> str:
    risky = [b for b in profile.blocks if b.verdict(profile.baseline, MIN_COMMITS) == "riskier than usual"]
    if not profile.total:
        return "Not enough history to say anything yet."
    if not risky:
        safer = [b for b in profile.blocks if b.verdict(profile.baseline, MIN_COMMITS) == "safer than usual"]
        if safer:
            best = min(safer, key=lambda b: b.rate)
            return (f"No 4-hour block is clearly riskier than average. One block is clearly <i>safer</i>: code written "
                    f"<b>{html.escape(best.label)}</b> later needed a fix {pct(best.rate)} of the time, vs "
                    f"{pct(profile.baseline)} on average." + size_note(best, profile.baseline) + who_note(best, profile.baseline))
        return ("No 4-hour block stands out clearly. They differ a little, but not more than chance would explain "
                "with this much data.")
    worst = max(risky, key=lambda b: b.rate)
    ratio = worst.rate / profile.baseline if profile.baseline else 0
    return (f"Code written <b>{html.escape(worst.label)}</b> later needed a fix {ratio:.1f}x as often as this "
            f"repo's average ({pct(worst.rate)} vs {pct(profile.baseline)})." + size_note(worst, profile.baseline)
            + who_note(worst, profile.baseline))


def block_rows(profile: Profile) -> str:
    rows = []
    for b in profile.blocks:
        lo, hi = b.interval()
        v = b.verdict(profile.baseline, MIN_COMMITS)
        color, icon = VERDICT_STYLE[v]
        rows.append(
            f"<tr><td>{html.escape(b.label)}</td><td class=n>{b.commits}</td><td class=n>{b.needed_fix}</td>"
            f"<td class=n>{pct(b.rate) if b.commits else '-'}</td>"
            f"<td class=n>{f'{pct(lo)}-{pct(hi)}' if b.commits else '-'}</td>"
            f"<td class=n>{pct(b.expected / b.commits) if b.commits and b.expected else '-'}</td>"
            f"<td class=n>{pct(b.expected_who / b.commits) if b.commits and b.expected_who else '-'}</td>"
            f"<td><span class=chip><span style=\"color:{color}\" aria-hidden=true>{icon}</span> {v}</span></td></tr>")
    return "".join(rows)


def header_counts(meta: dict, profile: Profile) -> str:
    read = plural(meta["analysed"], "commit")
    return f"{read} read, {profile.total} counted after leaving out recent, bot and untraceable ones."


def left_out_note(meta: dict) -> str:
    """One line under the table: what was left out of the numbers, and the time-zone caveat."""
    parts = []
    n = meta.get("excluded_untraceable", 0)
    if n:
        parts.append(f"{plural(n, 'commit')} that touched only docs, lock or data files "
                     "(the tracer skips those, so they could never show up as needing a fix)")
    n = meta.get("excluded_format", 0)
    if n:
        parts.append(f"{plural(n, 'bulk reformat commit')} (blame looks through those)")
    n = meta.get("excluded_bot", 0)
    if n:
        parts.append(f"{plural(n, 'commit')} by {'a bot' if n == 1 else 'bots'}")
    text = ""
    if parts:
        text = "Left out of these numbers: " + " and ".join(parts) + ". "
    n = meta.get("github_utc", 0)
    if n:
        text += (f"Caveat: {plural(n, 'counted commit')} {'was' if n == 1 else 'were'} made through GitHub's web or squash "
                 "button with a +0000 clock. GitHub may stamp commits like that in UTC, so the hour may not be the "
                 "author's own (not verified).")
    return f"<p class=sub>{text.strip()}</p>" if text else ""


def examples_html(examples: list[dict] | None) -> str:
    if not examples:
        return ""
    items = []
    for e in examples:
        items.append(
            f"<li><code>{e['sha'][:8]}</code> written at <b>{e['time']}</b> on the author's clock: "
            f"\u201c{html.escape(e['subject'])}\u201d<br><span class=sub>fixed {e['days']} days later by "
            f"<code>{e['fix_sha'][:8]}</code> \u201c{html.escape(e['fix_subject'])}\u201d</span></li>")
    why = ("" if examples[0].get("flagged") else
           ", the block the 2011 paper is about (not flagged in this repo: these show the method, not a finding)")
    return (f"<h2>Receipts: real commits from {html.escape(examples[0]['block'])}{why}</h2>"
            "<p class=sub>Commits from this block that a later fix changed. Check any of them with "
            "<code>git show &lt;id&gt;</code>.</p><ul class=ex>" + "".join(items) + "</ul>")


def render(repo_name: str, profile: Profile, meta: dict, people: list[Profile] | None = None,
           examples: list[dict] | None = None) -> str:
    people_html = ""
    if people:
        rows = []
        for p in people:
            late = p.blocks[0]
            rows.append(f"<tr><td>{html.escape(p.who)}</td><td class=n>{p.total}</td><td class=n>{pct(p.baseline)}</td>"
                        f"<td class=n>{late.commits}</td><td class=n>"
                        f"{pct(late.rate) if late.commits >= MIN_COMMITS else 'too little data'}</td>"
                        f"<td>{late.verdict(p.baseline, MIN_COMMITS) if late.commits >= MIN_COMMITS else ''}</td></tr>")
        people_html = (
            "<h2>Per person (top committers)</h2><p class=sub>Each person compared with their own average, "
            "because people keep different hours.</p><table><thead><tr><th>Author</th><th class=n>Commits</th>"
            "<th class=n>Share needed a fix</th><th class=n>Midnight-4 AM commits</th><th class=n>Midnight-4 AM rate</th><th>vs their own average</th>"
            "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Circadian report: {html.escape(repo_name)}</title>
<style>
:root{{--surface:#ffffff;--text-primary:#191919;--text-secondary:#666666;--grid:#e6e6e6;}}
@media (prefers-color-scheme: dark){{:root{{--surface:#191919;--text-primary:#efefef;--text-secondary:#9c9c9c;--grid:#333;}}}}
body{{margin:0;background:var(--surface);color:var(--text-primary);font:16px/1.5 -apple-system,system-ui,Segoe UI,sans-serif}}
main{{max-width:900px;margin:0 auto;padding:40px 24px 80px}}
h1{{font-size:30px;margin:0 0 4px}} h2{{font-size:20px;margin:40px 0 4px}}
.sub{{color:var(--text-secondary);margin:0 0 16px}}
.lead{{font-size:21px;margin:24px 0}}
.grid{{display:grid;grid-template-columns:minmax(280px,460px) 1fr;gap:32px;align-items:center}}
@media (max-width:760px){{.grid{{grid-template-columns:1fr}}}}
.clock{{width:100%;height:auto}} .clock .wedge:hover{{opacity:.75}}
.hl{{font-size:13px;fill:var(--text-secondary)}} .cbig{{font-size:26px;font-weight:600;fill:var(--text-primary)}}
.csmall{{font-size:12px;fill:var(--text-secondary)}} .cv{{font-size:12px;font-weight:600;fill:var(--text-primary)}}
.key{{font-size:14px;color:var(--text-secondary)}} .key div{{margin:8px 0;display:flex;gap:8px;align-items:center}}
.sw{{width:28px;height:12px;border-radius:3px;display:inline-block}}
table{{border-collapse:collapse;width:100%;font-size:15px}} th,td{{padding:8px 10px;border-bottom:1px solid var(--grid);text-align:left}}
th{{color:var(--text-secondary);font-weight:500}} .n{{text-align:right;font-variant-numeric:tabular-nums}}
.chip{{white-space:nowrap}} .ex li{{margin:10px 0}} .ex .sub{{font-size:14px}}
.caveat{{border-left:3px solid var(--grid);padding:4px 16px;color:var(--text-secondary);font-size:14px}}
</style></head><body><main>
<h1>Circadian: when does <code>{html.escape(repo_name)}</code> write its bugs?</h1>
<p class=sub>{header_counts(meta, profile)} {meta['fixes']} of {meta.get('total_fixes', meta['fixes'])} fix commits traced back with <code>git blame</code>{meta.get('window_note', '')}{meta.get('fail_note', '')}. Generated {datetime.now().strftime('%b %d, %Y %H:%M')}.</p>
<p class=lead>{headline(profile)}</p>
<p class=sub>"Later needed a fix" means a newer bug-fix commit changed lines this commit wrote (traced with <code>git blame</code>). {hour_note(profile)}</p>
<div class=grid>
{clock_svg(profile)}
<div class=key>
<div><b style="color:var(--text-primary)">How to read the clock</b></div>
<div>Each wedge is one hour of the day, on the author's own clock. Longer = a bigger share of that hour's commits later needed a fix. The centre gives the overall verdict.</div>
<div><span class=sw style="background:{WEDGE}"></span> <span class=sw style="background:{WEDGE};opacity:.3"></span> bright = many commits behind it; faint = few, so trust it less</div>
<div><svg width=28 height=12><line x1=0 y1=6 x2=28 y2=6 stroke="currentColor" stroke-width=1.5 stroke-dasharray="4 4"/></svg> repo average ({pct(profile.baseline)})</div>
<div><svg width=28 height=12><rect width=28 height=12 rx=3 fill="url(#hatch)" stroke="currentColor" stroke-width=.5/></svg> fewer than {MIN_COMMITS} commits: too little data to read</div>
<div><svg width=28 height=12><line x1=2 y1=6 x2=26 y2=6 stroke="#dc3c3d" stroke-width=5 stroke-linecap=round/></svg> <svg width=28 height=12><line x1=2 y1=6 x2=26 y2=6 stroke="#0aac23" stroke-width=5 stroke-linecap=round/></svg> outer ring: a 4-hour block that is clearly riskier (red) or safer (green); thin grey = not clearly different</div>
<div>Hover a wedge for exact numbers.</div>
</div></div>
<h2>Four-hour blocks</h2>
<p class=sub>"Riskier" or "safer" only when the 95% range does not include the repo average. "Size alone predicts" is the share we'd expect if only commit size mattered (bigger commits touch more lines, so fixes land on them more often). "Who alone predicts" is the share we'd expect from each author's own average, if the hour didn't matter at all. When either matches the share, it explains the difference, not the hour.</p>
<table><thead><tr><th>Time of day</th><th class=n>Commits</th><th class=n>Later needed a fix</th><th class=n>Share</th><th class=n>95% range</th><th class=n>Size alone predicts</th><th class=n>Who alone predicts</th><th>Verdict</th></tr></thead>
<tbody>{block_rows(profile)}</tbody></table>
{left_out_note(meta)}
{examples_html(examples)}
{people_html}
<h2>What this does and doesn't mean</h2>
<div class=caveat>
<p>A commit "later needed a fix" when a newer commit whose message looks like a bug fix changed lines it wrote (the SZZ method, Sliwerski, Zimmermann &amp; Zeller, 2005). That is a guess: some "fixes" aren't bugs, and some bugs are never fixed or never called a fix.</p>
<p><b>How good is that guess?</b> We hand-checked 48 random traced links in Flask (read by an AI reviewer, not a person): about 1 in 3 was a real bug origin (35%, 95% range 23%-50%). The rest were mostly "fixes" that weren't bugs, or code that broke later for other reasons. So every number here is noisy. Check your own repo with <code>python3 -m circadian audit</code>.</p>
<p>Six blocks are tested at once, so even with no real effect, about 1 time in 4 one block will look "riskier" or "safer" by chance. Treat a single flagged block as a lead to check, not a finding.</p>
<p>This shows a pattern, not a cause. Late-night commits may differ in other ways (rushed deadlines, different people, bigger changes).</p>
<p>The idea comes from Eyolfson, Tan &amp; Lam, "Do Time of Day and Developer Experience Affect Commit Bugginess?" (MSR 2011), which found midnight-4 AM commits buggier in the projects they studied. Your repo may differ, and that is what this tool checks.</p>
<p>The newest {meta['settle_days']} days of commits ({profile.excluded_recent} commits) are left out: bugs in them may not be found yet.</p>
</div>
</main></body></html>"""
