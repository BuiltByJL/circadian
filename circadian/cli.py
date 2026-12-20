"""Command line: circadian report | check | install-hook."""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from shlex import quote

from . import __version__
from .gitdata import GitError, git, is_repo, read_commits
from .report import MIN_COMMITS, pct, plural, render
from .stats import BLOCK_NAMES, Bucket, Profile, build_profile
from .szz import DEFAULT_LINE_LIMIT, NOT_A_BUG, commit_sizes, commit_time, trace, untraceable

CACHE = "circadian.json"
BLOCK_START = {name: a for (a, _), name in BLOCK_NAMES.items()}


def _git_dir(repo: str) -> Path:
    d = Path(git(repo, "rev-parse", "--git-dir").strip())
    return d if d.is_absolute() else Path(repo) / d


def _progress(i: int, n: int) -> None:
    if sys.stderr.isatty() and (i == n or i % 10 == 0):
        print(f"\r  tracing fix commits: {i}/{n}", end="" if i < n else "\n", file=sys.stderr)


def _history(path: str, since: str | None):
    repo = os.path.abspath(path)
    if not is_repo(repo):
        raise GitError(f"Not a git repository: {repo}")
    shallow, worktree = git(repo, "rev-parse", "--is-shallow-repository", "--is-inside-work-tree").splitlines()
    if shallow == "true":
        raise GitError("Shallow history can misattribute fixes. Use a full clone.")
    if worktree == "true":
        # Diff and blame paths are relative to the root, even when invoked in a subfolder.
        repo = git(repo, "rev-parse", "--show-toplevel").removesuffix("\n")
    print(f"Reading history of {repo} ...", file=sys.stderr)
    return repo, read_commits(repo, since=since)


def _as_of(value: str) -> datetime:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise argparse.ArgumentTypeError("expected YYYY-MM-DD")
    return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)


def _diff_note(skipped: int) -> str:
    if not skipped:
        return ""
    note = f"{plural(skipped, 'failed diff')} skipped"
    print(f"circadian: {note}. Links may be missing.", file=sys.stderr)
    return note


def cmd_report(a: argparse.Namespace) -> int:
    repo, commits = _history(a.repo, a.since)
    if not commits:
        print("No commits found.", file=sys.stderr)
        return 1
    res = trace(repo, commits, max_fixes=a.max_fixes, progress=_progress)
    docs_only = set()
    sizes = commit_sizes(repo, docs_only)
    all_commits = commits
    if res.window_start is not None:
        commits = [c for c in commits if commit_time(c) > res.window_start]
    skip = untraceable(sizes)
    as_of = a.as_of
    everyone = build_profile(commits, res.induced, settle_days=a.settle_days, now=as_of,
                             sizes=sizes, untraceable=skip,
                             format_commits=res.format_shas)
    n_people = 5 if a.people is None else a.people
    top = Counter(c.email for c in commits).most_common(n_people)
    people = []
    for email, _ in top:
        p = build_profile(commits, res.induced, who=email, email=email, settle_days=a.settle_days,
                          now=as_of, untraceable=skip,
                          format_commits=res.format_shas)
        if p.total >= MIN_COMMITS:
            people.append(p)
    linked = {fix for sha in everyone.kept_shas for fix in res.induced.get(sha, ())}
    meta = {"linked_fixes": len(linked), "analysed": len(all_commits), "fixes": len(res.fix_commits), "total_fixes": res.total_fixes,
            "settle_days": a.settle_days, "blame_failures": res.blame_failures,
            "counted": everyone.total, "excluded_untraceable": everyone.excluded_untraceable, "excluded_bot": everyone.excluded_bot,
            "excluded_format": everyone.excluded_format,
            "github_utc": sum(1 for c in commits if c.sha in everyone.kept_shas and github_utc(c))}
    meta["skipped_diffs"] = res.skipped
    if as_of:
        meta["as_of"] = as_of.date().isoformat()
    if skip - docs_only:
        meta["has_other_untraceable"] = True
    if res.window_start is not None:
        meta["window_note"] = (f" (only the newest fixes, so stats cover commits since "
                               f"{res.window_start.strftime('%b %Y')}: {plural(len(commits), 'commit')})")
    if res.blame_failures:
        meta["fail_note"] = f". Blame failed for {plural(res.blame_failures, 'file')}"
    if res.skipped:
        meta["fail_note"] = meta.get("fail_note", "") + ". " + _diff_note(res.skipped)
    if as_of:
        meta["window_note"] = meta.get("window_note", "") + f". Settling date {meta['as_of']} at 00:00 UTC"
    if res.limited_files:
        meta["limited_files"] = res.limited_files
        meta["fail_note"] = meta.get("fail_note", "") + (
            f". Only the first {DEFAULT_LINE_LIMIT} changed lines were checked in "
            f"{res.limited_files} large file change{'s' if res.limited_files != 1 else ''}")
    name = a.name or Path(repo).name
    out = Path(a.output or f"circadian-{name}.html")
    hide_people = a.anon and a.people is None  # --anon: no per-person section unless --people N was given
    shown = [dataclasses.replace(p, who=f"Author {i + 1}") for i, p in enumerate(people)] if a.anon else people
    examples = pick_examples(all_commits, res.induced, everyone, only=everyone.kept_shas)
    if a.anon:
        for example in examples:
            example["subject"] = example["fix_subject"] = "[subject hidden]"
    out.write_text(render(name, everyone, meta, shown if n_people and not hide_people else None, examples,
                          demo_repo=getattr(a, "demo_repo", None)), encoding="utf-8")
    cache = {
        "version": __version__,
        "made": datetime.now().isoformat(timespec="seconds"),
        "repo": name,
        "meta": meta,
        "everyone": everyone.to_dict(),
        "people": {p.who: p.to_dict() for p in people},
    }
    if not a.no_cache:
        (_git_dir(repo) / CACHE).write_text(json.dumps(cache, indent=1), encoding="utf-8")
    if a.json:
        # --anon: write the aliased profiles (their `who` is "Author N"), never the real-email ones
        public = dict(cache, people={} if hide_people else {s.who: s.to_dict() for s in shown}) if a.anon else cache
        Path(a.json).write_text(json.dumps(public, indent=1), encoding="utf-8")
    print(f"Report written: {out.resolve()}", file=sys.stderr)
    counts = (f"{everyone.needed_fix} of {plural(everyone.total, 'counted commit')} linked to a later fix "
              f"({pct(everyone.baseline)})." if everyone.total else "No counted commits. Rate unavailable.")
    print(f"{plural(len(all_commits), 'commit')} read, {plural(len(res.fix_commits), 'possible fix')} examined, "
          f"{len(linked)} linked to counted commits. {counts}")
    for b in everyone.blocks:
        print(f"  {b.label:<14} {b.commits:>6} {'commit' if b.commits == 1 else 'commits':<7}  {pct(b.rate) if b.commits else '-':>6}  "
              f"{b.verdict(everyone.baseline, MIN_COMMITS)}")
    return 0


def _load_report(path: str) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"cannot read {path}: {e}") from e
    if not isinstance(data, dict):
        raise ValueError(f"{path} is not a circadian report JSON")
    return data


def cmd_replicate(a: argparse.Namespace) -> int:
    from .meta import analyse_repo, study
    from .study import render_study

    def load(paths):
        out = []
        for p in paths:
            data = _load_report(p)
            try:
                row = analyse_repo(data, data.get("repo") or Path(p).stem)
                if row["commits"] != data["everyone"]["total"]:
                    raise ValueError("inconsistent commit total")
                out.append(row)
            except ValueError as e:
                raise ValueError(f"{p}: {e}") from e
        return out

    try:
        paths = a.inputs + (a.pilot or [])
        if len({Path(f).resolve() for f in paths}) != len(paths):
            raise ValueError("duplicate input file would count a repository twice")
        repos, pilots = load(a.inputs), load(a.pilot or [])
        if len({r["repo"] for r in repos + pilots}) != len(paths):
            raise ValueError("duplicate repo name across study inputs. Use --name for distinct repositories")
        prereg = Path(a.prereg).read_text(encoding="utf-8") if a.prereg else None
    except (ValueError, OSError) as e:
        print(f"circadian replicate: {e}", file=sys.stderr)
        return 2
    result = study(repos, pilots)
    Path(a.output).write_text(render_study(result, a.title, prereg), encoding="utf-8")
    if a.json:
        Path(a.json).write_text(json.dumps(result, indent=1, allow_nan=False), encoding="utf-8")
    print(f"Study written: {Path(a.output).resolve()}", file=sys.stderr)
    for key in ("primary", "secondary"):
        w = result["windows"][key]
        pooled = w["pooled"]
        if pooled["pooled"]:
            fixed = pooled["fixed"]
            print(f"  {key} ({w['name']}): {fixed['rr']:.2f} [{fixed['low']:.2f}, {fixed['high']:.2f}] "
                  f"over {pooled['n_repos']} repos (fixed effect)")
            d = pooled["random"]
            line = f"{d['rr']:.2f} [{d['low']:.2f}, {d['high']:.2f}] over {pooled['n_repos']} repos (random effects)"
        else:
            line = "not enough repos to pool"
        print(f"  {key} ({w['name']}): {line}")
    return 0


def github_utc(c) -> bool:
    """Committed by GitHub's web/squash button with a +0000 author offset: the hour may be GitHub's UTC, not the author's."""
    off = c.when.utcoffset()
    return c.committer_email == "noreply@github.com" and off is not None and not off


def cmd_audit(a: argparse.Namespace) -> int:
    from .audit import build_sheet, sample_pairs

    repo, commits = _history(a.repo, a.since)
    if not commits:
        print("No commits found.", file=sys.stderr)
        return 1
    pairs: list = []
    res = trace(repo, commits, max_fixes=a.max_fixes, progress=_progress, pairs=pairs)
    _diff_note(res.skipped)
    sizes = commit_sizes(repo)
    kept_commits = commits
    if res.window_start is not None:
        kept_commits = [c for c in commits if commit_time(c) > res.window_start]
    # same exclusions as `report`: only commits the statistics counted can be an origin
    everyone = build_profile(kept_commits, res.induced, settle_days=a.settle_days, now=a.as_of, sizes=sizes,
                             untraceable=untraceable(sizes), format_commits=res.format_shas)
    pairs = [p for p in pairs if p["origin"] in everyone.kept_shas]
    if not pairs:
        print("No traced pairs to audit.", file=sys.stderr)
        return 1
    sample = sample_pairs(pairs, a.n, a.seed)
    name = a.name or Path(repo).name
    out = Path(a.output or f"circadian-audit-{name}.md")
    sheet = build_sheet(repo, name, sample, {c.sha: c for c in commits}, len(pairs), a.seed, a.max_fixes)
    if a.as_of:
        sheet += f"\nSettling date {a.as_of.date()} at 00:00 UTC, {plural(a.settle_days, 'day')} excluded.\n"
    out.write_text(sheet, encoding="utf-8")
    print("Private subjects, filenames, source and diffs. Save outside the checkout.", file=sys.stderr)
    print(f"Audit sheet written: {out.resolve()} ({plural(len(sample), 'pair')} of {len(pairs)})", file=sys.stderr)
    return 0


def cmd_audit_score(a: argparse.Namespace) -> int:
    from .audit import parse_sheet, score

    try:
        counts = parse_sheet(Path(a.sheet).read_text(encoding="utf-8"))
    except OSError as e:
        print(f"circadian audit-score: cannot read {a.sheet}: {e}", file=sys.stderr)
        return 2
    s = score(counts)
    print(f"real bug origin: {counts['real']}   not a bug origin: {counts['not']}   can't tell: {counts['unsure']}")
    if counts["unfilled"] or counts["ambiguous"]:
        print(f"unfilled: {counts['unfilled']}   more than one box ticked: {counts['ambiguous']}   (both left out)")
    if s["precision"] is None:
        print("No decided items yet: tick real or not on some pairs, then run this again.")
    else:
        print(f"precision = real / (real + not) = {counts['real']}/{s['decided']} = {100 * s['precision']:.0f}% "
              f"(95% range {100 * s['low']:.0f}%-{100 * s['high']:.0f}%, Wilson). \"Can't tell\" items are left out.")
    return 0


def pick_examples(commits, induced, profile: Profile, n: int = 3, only=None) -> list[dict]:
    """Real fix-inducing commits from the flagged block (or midnight-4 AM, the block the 2011 paper is about).

    `only` limits them to commits the statistics actually counted.
    """
    flagged = [b for b in profile.blocks if b.verdict(profile.baseline, MIN_COMMITS) == "riskier than usual"]
    target = max(flagged, key=lambda b: b.rate) if flagged else profile.blocks[0]
    lo = BLOCK_START[target.label]
    by_sha = {c.sha: c for c in commits}
    out = []
    for c in commits:  # newest first
        if c.sha not in induced or not (lo <= c.hour < lo + 4) or (only is not None and c.sha not in only):
            continue
        fix = by_sha.get(induced[c.sha][-1])
        if fix is None:
            continue
        # Rebasing preserves author clocks even when their order is reversed.
        days = (commit_time(fix) - commit_time(c)).days
        out.append({"block": target.label, "flagged": bool(flagged), "own_subject_trivial": bool(NOT_A_BUG.search(c.subject)), "sha": c.sha, "time": f"{c.hour % 12 or 12}:{c.when.minute:02d} {'AM' if c.hour < 12 else 'PM'}", "subject": c.subject[:90],
                    "fix_sha": fix.sha, "fix_subject": fix.subject[:90], "days": max(days, 0)})
    strong = re.compile(r"\b(bug|crash|error|exception|regression|broken|wrong|incorrect|fail)", re.IGNORECASE)
    # clearest receipts: the fix names a real failure and came within 1-90 days
    # a typo/format commit that merely last touched a line is a classic SZZ false alarm: show those last
    out.sort(key=lambda e: (e["own_subject_trivial"], not strong.search(e["fix_subject"]), not 1 <= e["days"] <= 90,
                            e["days"]))
    return out[:n]


def _profile_from_dict(d: dict) -> Profile:
    def buckets(items):
        return [Bucket(x["label"], x["commits"], x["needed_fix"], x.get("expected", 0),
                       x.get("expected_who", 0)) for x in items]

    from .meta import validate_hours

    validate_hours(d["hours"], d["total"])
    if any(h["label"] != f"{i:02d}:00" for i, h in enumerate(d["hours"])):
        raise ValueError("unordered profile hours")
    # A damaged cache must never turn a strict check into a false block.
    if [b["label"] for b in d["blocks"]] != list(BLOCK_START):
        raise ValueError("incomplete profile")
    for field in ("commits", "needed_fix"):
        counts = [h[field] for h in d["hours"]]
        totals = [b[field] for b in d["blocks"]]
        if totals != [sum(counts[i:i + 4]) for i in range(0, 24, 4)] or sum(totals) != d.get(
                "total" if field == "commits" else "needed_fix"):
            raise ValueError("inconsistent profile")
    return Profile(who=d["who"], total=d["total"], needed_fix=d["needed_fix"], hours=buckets(d["hours"]),
                   blocks=buckets(d["blocks"]), excluded_recent=d.get("excluded_recent", 0))


def check_message(cache: dict, email: str | None, hour: int) -> tuple[bool, str]:
    """Return (risky, message) for committing at `hour`."""
    profile = _profile_from_dict(cache["everyone"])
    whose = "this repo's"
    mine = cache.get("people", {}).get(email or "")
    if mine:
        p = _profile_from_dict(mine)
        if p.block_for_hour(hour).commits >= MIN_COMMITS:
            profile, whose = p, "your own"
    block = profile.block_for_hour(hour)
    verdict = block.verdict(profile.baseline, MIN_COMMITS)
    if verdict == "too little data":
        return False, f"circadian: too little data for {block.label} in {whose} history (no warning)."
    if verdict != "riskier than usual":
        direction = "below average" if verdict == "safer than usual" else verdict
        return False, f"circadian: {block.label} link rate is {direction} in {whose} history (no warning)."
    ratio = block.rate / profile.baseline if profile.baseline else 0
    comparisons = []
    if block.expected_who:
        comparisons.append(f"author mix {pct(block.expected_who / block.commits)}")
    if block.expected:
        comparisons.append(f"commit size {pct(block.expected / block.commits)}")
    context = "  Estimates from other hours: " + ", ".join(comparisons) + ".\n" if comparisons else ""
    msg = (
        f"\n  circadian: it's {block.label.lower()} on your clock.\n"
        f"  In {whose} history, {block.needed_fix} of {block.commits} commits linked to possible fixes.\n"
        f"  {pct(block.rate)} vs {pct(profile.baseline)} average ({ratio:.1f}x as often).\n"
        f"{context}"
        "  The trigger uses raw rates and ignores the contributor-adjusted estimate.\n"
        "  Optional review: inspect git diff --staged and consider running tests.\n"
    )
    return True, msg


def cmd_check(a: argparse.Namespace) -> int:
    try:
        return _check(a)
    except Exception as e:  # a broken cache or bad setting must never block a commit
        if a.profile:
            print(f"circadian: invalid saved profile ({e})", file=sys.stderr)
            return 2
        if a.verbose:
            print(f"circadian: check skipped ({e})", file=sys.stderr)
        return 0


def _check(a: argparse.Namespace) -> int:
    if a.profile:
        cache = _load_report(a.profile)
        email = None
    else:
        repo = os.path.abspath(a.repo)
        path = _git_dir(repo) / CACHE  # cmd_check reports Git errors only with -v
        if not path.exists():
            if a.verbose:
                print("circadian: no profile yet. From the Circadian folder, run\n"
                      f"  python3 -m circadian report {quote(repo)} --anon", file=sys.stderr)
            return 0
        cache = json.loads(path.read_text(encoding="utf-8"))
        try:
            email = git(repo, "config", "user.email").strip().lower()
        except GitError:
            email = None
    hour = a.hour
    if hour is None and os.environ.get("CIRCADIAN_FAKE_HOUR"):  # for demos and videos only
        hour = int(os.environ["CIRCADIAN_FAKE_HOUR"])
    if hour is None:
        hour = datetime.now().hour
    risky, msg = check_message(cache, email, hour)
    if risky or a.verbose:
        if a.profile:
            print(f"Saved report: {cache['repo']} (simulated hour {hour:02d})", file=sys.stderr)
        print(msg, file=sys.stderr)
        if risky and a.strict:
            print("Strict check failed (exit 1).", file=sys.stderr)
    return 1 if (risky and a.strict) else 0


HOOK = """#!/bin/sh
# circadian pre-commit nudge (installed by `circadian install-hook`)
{command}
exit 0
"""


def cmd_install_hook(a: argparse.Namespace) -> int:
    repo = os.path.abspath(a.repo)
    hooks = Path(repo) / git(repo, "rev-parse", "--git-path", "hooks").removesuffix("\n")
    common = Path(repo) / git(repo, "rev-parse", "--git-common-dir").removesuffix("\n")
    target = hooks / "pre-commit"
    if target.is_symlink() or not hooks.resolve().is_relative_to(common.resolve()):
        print("Circadian hooks contain absolute installation paths. Check core.hooksPath. "
              "Install only inside Git's metadata directory without a pre-commit symlink.",
              file=sys.stderr)
        return 1
    pkg = quote(str(Path(__file__).resolve().parent.parent))
    tail = "--strict || exit 1" if a.strict else "|| true"
    command = (f'PYTHONPATH={pkg}"${{PYTHONPATH:+{os.pathsep}$PYTHONPATH}}" '
               f'{quote(sys.executable)} -m circadian check . {tail}')
    if target.exists() and not a.force:
        print(f"A pre-commit hook already exists at {target}. Not touching it. "
              "For a private shell hook, add this line once before its final exit. "
              f"To uninstall, remove just that line.\n  {command}", file=sys.stderr)
        return 1
    hooks.mkdir(parents=True, exist_ok=True)
    script = HOOK.format(command=command)
    target.write_bytes(script.encode("utf-8"))  # Keep the shebang and shell commands LF-only on Windows.
    target.chmod(0o755)
    print(f"Installed: {target}\nTo uninstall, remove this file if it is still unchanged.", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="circadian", description="Which hours have more commits linked to possible later fixes?")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("report", help="analyse a repo and write an HTML clock report")
    r.add_argument("repo", nargs="?", default=".")
    r.add_argument("-o", "--output")
    r.add_argument("--name", help="name shown in the report")
    r.add_argument("--since", help="only commits after this date, e.g. 2020-01-01")
    r.add_argument("--max-fixes", type=int, default=400, help="newest N fix commits to trace (default 400)")
    r.add_argument("--settle-days", type=int, default=30, help="ignore commits newer than this (default 30)")
    r.add_argument("--people", type=int, default=None,
                   help="top N committers to profile (default 5, 0 = none; with --anon the section is left out unless you give N)")
    r.add_argument("--anon", action="store_true", help="show authors as Author 1, 2... in the report")
    r.add_argument("--json", help="also write the numbers to this JSON file")
    r.add_argument("--no-cache", action="store_true", help="don't save the profile inside .git/")
    r.set_defaults(fn=cmd_report)

    c = sub.add_parser("check", help="suggest an optional review based on historical link rates")
    c.add_argument("repo", nargs="?", default=".")
    c.add_argument("--profile", help="replay a saved report JSON using repo totals, without opening a repo")
    c.add_argument("--hour", type=int, choices=range(24), metavar="H", help="pretend it is this hour (0-23)")
    c.add_argument("--strict", action="store_true", help="exit 1 when prompted (blocks the commit)")
    c.add_argument("-v", "--verbose", action="store_true")
    c.set_defaults(fn=cmd_check)

    h = sub.add_parser("install-hook", help="add a pre-commit nudge to a repo")
    h.add_argument("repo", nargs="?", default=".")
    h.add_argument("--strict", action="store_true")
    h.add_argument("--force", action="store_true", help="replace an existing pre-commit hook")
    h.set_defaults(fn=cmd_install_hook)

    p = sub.add_parser("replicate", help="pool several `report --json` files into one study page")
    p.add_argument("inputs", nargs="+", help="JSON files written by `report --json`")
    p.add_argument("-o", "--output", required=True, help="where to write the HTML")
    p.add_argument("--json", help="also write every per-repo and pooled number to this JSON file")
    p.add_argument("--pilot", nargs="+", action="extend", help="pilot report JSONs: shown, never pooled (put last)")
    p.add_argument("--prereg", help="text file with the pre-registration, shown word for word")
    p.add_argument("--title", default="Circadian replication study")
    p.set_defaults(fn=cmd_replicate)

    u = sub.add_parser("audit", help="write a sheet of random traced pairs for you to check by hand")
    u.add_argument("repo", nargs="?", default=".")
    u.add_argument("-n", type=int, default=50, help="pairs to draw (default 50)")
    u.add_argument("--seed", type=int, default=2026)
    u.add_argument("--max-fixes", type=int, default=400, help="same as report (default 400)")
    u.add_argument("--since", help="same as report")
    u.add_argument("--settle-days", type=int, default=30, help="same as report (default 30)")
    u.add_argument("--name", help="name shown in the sheet")
    u.add_argument("-o", "--output", help="save outside the checkout (default circadian-audit-<repo>.md)")
    for parser in (r, u):
        parser.add_argument("--as-of", type=_as_of, metavar="YYYY-MM-DD",
                            help="anchor the settling period at midnight UTC (default: now). Pin HEAD separately.")
    u.set_defaults(fn=cmd_audit)

    us = sub.add_parser("audit-score", help="score a filled audit sheet: precision with a 95% range")
    us.add_argument("sheet")
    us.set_defaults(fn=cmd_audit_score)

    d = sub.add_parser("demo", help="one-command tour on a SYNTHETIC repo (planted pattern)")
    d.add_argument("-o", "--output", help="where to write the HTML (default circadian-demo-SYNTHETIC.html)")
    d.add_argument("--keep", help="build the synthetic repo at this new path instead of a temp folder")
    d.add_argument("--open", action="store_true", help="open the report in your browser")
    d.set_defaults(fn=lambda a: __import__("circadian.demo", fromlist=["run_demo"]).run_demo(a.output, a.keep, a.open))

    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except GitError as e:
        print(f"circadian {a.cmd}: {e}", file=sys.stderr)
        return 2
