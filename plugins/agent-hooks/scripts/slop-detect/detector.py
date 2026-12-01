#!/usr/bin/env python3
"""Deterministic design-slop detector — no LLM, no network, stdlib only.

Reimplements the *source/regex-detectable subset* of pbakaus/impeccable's
deterministic slop-detector rule list + thresholds (Apache-2.0). Attribution and
the pinned upstream commit are in the repository's NOTICE file. We reimplement the
rule list only — none of impeccable's executable plumbing (CLI, worker,
browser extension, hook.mjs) is vendored.

Scope. This checker runs on CSS/HTML/JSX/TSX/Vue/Svelte *source text*. The
DOM/geometry-only rules in impeccable's catalog (WCAG contrast, line-length,
cramped-padding, overflow, computed-typography) need a live browser and are out
of scope for a static PostToolUse hook; they need a browser-based check. This module covers the ~14 rules that are decidable
from source alone.

Safety contract:
  - Read-only. Never writes or mutates any file.
  - Max-file-size cap: files above MAX_BYTES are skipped with a warning, never
    read into memory whole beyond the cap. (Wall-clock timeout is owned by the
    bash wrapper.)
  - Fail-safe: any internal error degrades to a clean skip (exit 0, nothing
    printed to the findings stream) — a detector crash never blocks or corrupts
    an operator's edit.

Waivers:
  - `<!-- slop-disable rule-id [rule-id...] -->`  (HTML/JSX comment)
  - `/* slop-disable rule-id [rule-id...] */`     (CSS/JS block comment)
  - `// slop-disable rule-id [rule-id...]`         (line comment)
  A waiver MUST name >=1 rule id. It suppresses those rule ids on its own line
  and the immediately following line only (next element/line scope) — never the
  whole file. A bare `slop-disable` with no rule id is NOT honored (it is
  reported as `bare-waiver`, never treated as disable-all). The per-file count
  of active waivers is printed so a wholesale-suppressed file stays visible.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

MAX_BYTES = 2 * 1024 * 1024  # 2 MB — skip pathological inputs, never hang.

# File extensions this checker understands (the UI-source allowlist).
UI_EXTS = {".css", ".scss", ".sass", ".less", ".html", ".htm",
           ".jsx", ".tsx", ".vue", ".svelte", ".astro"}

OVERUSED_FONTS = (
    "Inter", "Roboto", "Open Sans", "Lato", "Montserrat", "Arial", "Helvetica",
    "Fraunces", "Geist Sans", "Geist Mono", "Geist", "Mona Sans",
    "Plus Jakarta Sans", "Space Grotesk", "Recoleta", "Instrument Sans",
    "Instrument Serif",
)

BUZZWORDS = (
    "streamline your", "empower your", "supercharge your", "unleash your",
    "unleash the power", "leverage the power", "built for the modern",
    "trusted by leading", "trusted by the world", "best-in-class",
    "industry-leading", "world-class", "enterprise-grade", "next-generation",
    "cutting-edge", "transform your business", "revolutionize", "game-changer",
    "game changing", "mission-critical", "best of breed", "future-proof",
    "future proof", "seamless experience", "seamlessly integrate",
    "drive engagement", "drive growth", "drive results", "harness the power",
)

PURPLE_HEX = re.compile(
    r"#(?:7c3aed|8b5cf6|a855f7|9333ea|7e22ce|6d28d9|6366f1|764ba2|667eea)\b", re.I
)

# Tailwind text size tokens → px (for flat-type-hierarchy).
TW_TEXT_PX = {
    "xs": 12, "sm": 14, "base": 16, "lg": 18, "xl": 20, "2xl": 24, "3xl": 30,
    "4xl": 36, "5xl": 48, "6xl": 60, "7xl": 72, "8xl": 96, "9xl": 128,
}

RULE_MESSAGES = {
    "side-tab": "Thick colored border on one side of a card — the most recognizable tell of AI-generated UIs. Use a subtler accent or remove it.",
    "border-accent-on-rounded": "Thick accent border on a rounded card — the border clashes with the corners. Remove the border or the radius.",
    "gradient-text": "Gradient text is decorative rather than meaningful — a common AI tell.",
    "ai-color-palette": "Purple/violet gradients (and cyan-on-dark) are the most recognizable tells of AI-generated UIs.",
    "gray-on-color": "Gray text looks washed out on a colored background. Use a darker shade of the background color instead.",
    "bounce-easing": "Bounce/elastic easing feels dated. Use exponential easing (ease-out-quart/quint/expo).",
    "overused-font": "Inter/Roboto/Fraunces/Geist/Plus Jakarta Sans/Space Grotesk are used on so many sites they no longer feel distinctive.",
    "single-font": "Only one font family is used. Pair a distinctive display font with a refined body font.",
    "flat-type-hierarchy": "Font sizes are too close together — aim for at least a 1.25 ratio between steps.",
    "layout-transition": "Animating width/height/padding/margin causes layout thrash. Use transform and opacity instead.",
    "broken-image": "<img> with empty, missing, or placeholder src ships as a broken-image box.",
    "em-dash-overuse": "Repeated em/en-dashes in copy are an AI cadence tell. Restructure with periods, commas, or a hyphen.",
    "marketing-buzzword": "Generic SaaS phrases (streamline / empower / world-class / enterprise-grade / next-generation) are instant AI tells.",
    "numbered-section-markers": "Numbered display markers as section labels (01, 02, 03) are AI editorial scaffolding.",
    "bare-waiver": "A `slop-disable` waiver names no rule id. Name >=1 rule id — a bare disable-all is not honored.",
}


class Finding:
    __slots__ = ("line", "rule", "snippet")

    def __init__(self, line: int, rule: str, snippet: str):
        self.line = line
        self.rule = rule
        self.snippet = snippet


def _has_rounded(line: str) -> bool:
    return re.search(r"\brounded(?:-\w+)?\b", line) is not None


def _has_border_radius(line: str) -> bool:
    return re.search(r"border-radius\s*:", line, re.I) is not None


def _color_is_neutral(text_after: str) -> bool:
    """True if the border color right after 'solid' is grayscale (skip it)."""
    m = re.search(r"#([0-9a-fA-F]{6})\b", text_after)
    if m:
        r, g, b = int(m.group(1)[0:2], 16), int(m.group(1)[2:4], 16), int(m.group(1)[4:6], 16)
        return (max(r, g, b) - min(r, g, b)) < 30
    m = re.search(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", text_after)
    if m:
        r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return (max(r, g, b) - min(r, g, b)) < 30
    return False  # var()/keyword/no color → treat as chromatic → fire


def _is_full_page(text: str) -> bool:
    """Page-level rules (single-font, flat-type-hierarchy) only make sense over a
    whole page. On a component fragment you can't see every font/size, so firing
    them there is a false positive. Gate on a full-page signal."""
    return re.search(r"<!doctype\s+html|<html\b|<head\b", text, re.I) is not None


def _strip_to_text(src: str) -> str:
    """Rough visible-text extraction: drop tags, <style>/<script>, comments."""
    src = re.sub(r"<style\b[^>]*>.*?</style>", " ", src, flags=re.I | re.S)
    src = re.sub(r"<script\b[^>]*>.*?</script>", " ", src, flags=re.I | re.S)
    src = re.sub(r"<!--.*?-->", " ", src, flags=re.S)
    src = re.sub(r"<[^>]+>", " ", src)
    return src


# --- individual detectors ----------------------------------------------------

def r_side_tab(lines, text, findings):
    for i, line in enumerate(lines, 1):
        for m in re.finditer(r"\bborder-[lrse]-(\d+)\b", line):
            n = int(m.group(1))
            thr = 2 if _has_rounded(line) else 4
            if n >= thr:
                findings.append(Finding(i, "side-tab", m.group(0)))
        for m in re.finditer(r"border-(?:left|right)\s*:\s*(\d+)px\s+solid([^;}\n]*)", line, re.I):
            n = int(m.group(1))
            if _color_is_neutral(m.group(2)):
                continue
            thr = 2 if _has_border_radius(line) else 3
            if n >= thr:
                findings.append(Finding(i, "side-tab", m.group(0).strip()))


def r_border_accent_rounded(lines, text, findings):
    for i, line in enumerate(lines, 1):
        for m in re.finditer(r"\bborder-[tb]-(\d+)\b", line):
            if _has_rounded(line) and int(m.group(1)) >= 1:
                findings.append(Finding(i, "border-accent-on-rounded", m.group(0)))
        for m in re.finditer(r"border-(?:top|bottom)\s*:\s*(\d+)px\s+solid", line, re.I):
            if int(m.group(1)) >= 3 and _has_border_radius(line):
                findings.append(Finding(i, "border-accent-on-rounded", m.group(0).strip()))


def r_gradient_text(lines, text, findings):
    for i, line in enumerate(lines, 1):
        if re.search(r"(?:-webkit-)?background-clip\s*:\s*text", line, re.I) and re.search(r"gradient", line, re.I):
            findings.append(Finding(i, "gradient-text", "background-clip:text over gradient"))
        elif re.search(r"\bbg-clip-text\b", line) and re.search(r"\bbg-gradient-to-", line):
            findings.append(Finding(i, "gradient-text", "bg-clip-text + bg-gradient"))


def r_ai_palette(lines, text, findings):
    for i, line in enumerate(lines, 1):
        for m in re.finditer(r"\btext-(?:purple|violet|indigo)-\d+\b", line):
            if re.search(r"\btext-(?:[2-9]xl|[3-9]xl)\b|<h[1-3]\b", line):
                findings.append(Finding(i, "ai-color-palette", m.group(0) + " (heading)"))
                break
        if re.search(r"\bfrom-(?:purple|violet|indigo)-\d+\b", line) and \
           re.search(r"\bto-(?:purple|violet|indigo|blue|cyan|pink|fuchsia)-\d+\b", line):
            findings.append(Finding(i, "ai-color-palette", "purple gradient stops"))
        m = PURPLE_HEX.search(line)
        if m:
            findings.append(Finding(i, "ai-color-palette", m.group(0)))


def r_gray_on_color(lines, text, findings):
    bg = re.compile(r"\bbg-(?:red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d+\b")
    for i, line in enumerate(lines, 1):
        if bg.search(line):
            m = re.search(r"\btext-(?:gray|slate|zinc|neutral|stone)-\d+\b", line)
            if m:
                findings.append(Finding(i, "gray-on-color", m.group(0)))


def r_bounce_easing(lines, text, findings):
    for i, line in enumerate(lines, 1):
        if re.search(r"\banimate-bounce\b", line):
            findings.append(Finding(i, "bounce-easing", "animate-bounce"))
        if re.search(r"animation(?:-name)?\s*:\s*[^;{}]*(?:bounce|elastic|wobble|jiggle|spring)", line, re.I):
            findings.append(Finding(i, "bounce-easing", "bounce/elastic keyframe"))
        for m in re.finditer(r"cubic-bezier\(\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\)", line):
            try:
                y1, y2 = float(m.group(2)), float(m.group(4))
            except ValueError:
                continue
            if y1 < -0.1 or y1 > 1.1 or y2 < -0.1 or y2 > 1.1:
                findings.append(Finding(i, "bounce-easing", m.group(0)))


def r_overused_font(lines, text, findings):
    pat = re.compile(r"font-family\s*:\s*['\"]?(" +
                     "|".join(re.escape(f) for f in OVERUSED_FONTS) + r")\b", re.I)
    for i, line in enumerate(lines, 1):
        m = pat.search(line)
        if m:
            findings.append(Finding(i, "overused-font", m.group(1)))


def r_layout_transition(lines, text, findings):
    layout = re.compile(r"\b(?:(?:max|min)-)?(?:width|height)\b|\bpadding\b|\bmargin\b")
    for i, line in enumerate(lines, 1):
        for m in re.finditer(r"transition(?:-property)?\s*:\s*([^;{}]+)", line, re.I):
            val = m.group(1)
            if re.search(r"\ball\b", val):
                continue
            if layout.search(val):
                findings.append(Finding(i, "layout-transition", m.group(0).strip()))


def r_broken_image(lines, text, findings):
    for i, line in enumerate(lines, 1):
        for m in re.finditer(r"""<img\b[^>]*?\bsrc\s*=\s*(?:""|''|"\s+"|'\s+'|"#"|'#')""", line, re.I):
            findings.append(Finding(i, "broken-image", "empty/placeholder src"))
        for m in re.finditer(r"<img\b((?:(?!\bsrc\s*=)[^>])*)>", line, re.I):
            findings.append(Finding(i, "broken-image", "no src attribute"))


def r_em_dash(lines, text, findings):
    visible = _strip_to_text(text)
    count = len(re.findall(r"[—–]", visible))
    if count >= 5:
        # attribute to the first line carrying an em/en dash
        for i, line in enumerate(lines, 1):
            if re.search(r"[—–]", line):
                findings.append(Finding(i, "em-dash-overuse", f"{count} em/en-dashes in copy"))
                break


def r_buzzwords(lines, text, findings):
    visible = _strip_to_text(text).lower()
    for w in BUZZWORDS:
        if w in visible:
            # locate first line
            for i, line in enumerate(lines, 1):
                if w in line.lower():
                    findings.append(Finding(i, "marketing-buzzword", f'"{w}"'))
                    break


def r_numbered_markers(lines, text, findings):
    visible = _strip_to_text(text)
    seen = []
    for m in re.finditer(r"\b(0[1-9]|1[0-2])\b", visible):
        v = int(m.group(1))
        if v not in seen:
            seen.append(v)
    ordered = sorted(seen)
    sequential = sum(1 for a, b in zip(ordered, ordered[1:]) if b == a + 1)
    if len(seen) >= 3 and sequential >= 2:
        findings.append(Finding(1, "numbered-section-markers",
                                "sequence: " + ", ".join(f"{n:02d}" for n in ordered[:6])))


def r_font_diversity(lines, text, findings):
    if not _is_full_page(text):
        return  # page-level rules don't fire on component fragments
    fonts = set()
    for m in re.finditer(r"font-family\s*:\s*([^;}\n]+)", text, re.I):
        primary = m.group(1).split(",")[0].strip().strip("'\"").lower()
        if primary and primary not in ("inherit", "initial", "unset", "var"):
            if not primary.startswith("var("):
                fonts.add(primary)
    for m in re.finditer(r"family=([A-Za-z0-9 +]+)", text):  # google fonts url
        fonts.add(m.group(1).replace("+", " ").strip().lower())
    if len(fonts) == 1 and len(lines) >= 20:
        findings.append(Finding(1, "single-font", f"only font: {next(iter(fonts))}"))

    # flat-type-hierarchy
    sizes = set()
    for m in re.finditer(r"font-size\s*:\s*([\d.]+)(px|rem)", text, re.I):
        v = float(m.group(1)) * (16 if m.group(2).lower() == "rem" else 1)
        sizes.add(round(v))
    for m in re.finditer(r"\btext-(xs|sm|base|lg|xl|[2-9]xl)\b", text):
        sizes.add(TW_TEXT_PX[m.group(1)])
    if len(sizes) >= 3 and max(sizes) / min(sizes) < 2.0:
        findings.append(Finding(1, "flat-type-hierarchy",
                                f"sizes {sorted(sizes)} (ratio {max(sizes)/min(sizes):.2f}:1)"))


DETECTORS = [
    r_side_tab, r_border_accent_rounded, r_gradient_text, r_ai_palette,
    r_gray_on_color, r_bounce_easing, r_overused_font, r_layout_transition,
    r_broken_image, r_em_dash, r_buzzwords, r_numbered_markers, r_font_diversity,
]


# --- waivers -----------------------------------------------------------------

WAIVER_RE = re.compile(r"slop-disable\b([^\n>*/]*)")


def collect_waivers(lines):
    """Return (waivers, bare_lines). waivers: {line_no: set(rule_ids)}.

    A waiver on line N covers line N and N+1 for the named rules.
    """
    waivers: dict[int, set] = {}
    bare = []
    for i, line in enumerate(lines, 1):
        m = WAIVER_RE.search(line)
        if not m:
            continue
        # Only real rule-id-shaped tokens count. This also drops the stray `--`
        # that `-->` / `*/` comment terminators would otherwise leak in, so a
        # bare `<!-- slop-disable -->` is correctly seen as naming no rule.
        ids = [t for t in re.split(r"[,\s]+", m.group(1).strip())
               if re.match(r"^[a-z][a-z0-9-]*$", t)]
        if not ids:
            bare.append(i)
            continue
        for target in (i, i + 1):
            waivers.setdefault(target, set()).update(ids)
    return waivers, bare


def is_waived(f: Finding, waivers) -> bool:
    ids = waivers.get(f.line)
    return bool(ids) and f.rule in ids


# --- driver ------------------------------------------------------------------

def scan_file(path: str):
    """Return (findings, waiver_count, skipped_reason|None)."""
    try:
        if os.path.splitext(path)[1].lower() not in UI_EXTS:
            return [], 0, "not-a-ui-file"
        size = os.path.getsize(path)
        if size > MAX_BYTES:
            return [], 0, f"too-large ({size} bytes > {MAX_BYTES})"
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        lines = text.splitlines()
        waivers, bare = collect_waivers(lines)
        findings: list[Finding] = []
        for det in DETECTORS:
            try:
                det(lines, text, findings)
            except Exception:
                continue  # a single rule failing never sinks the scan
        kept = [f for f in findings if not is_waived(f, waivers)]
        for b in bare:
            kept.append(Finding(b, "bare-waiver", "slop-disable with no rule id"))
        active = sum(len(v) for v in waivers.values()) // 2  # counted twice (N, N+1)
        return kept, active, None
    except Exception as exc:  # fail-safe: never raise to the caller
        return [], 0, f"error:{type(exc).__name__}"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Deterministic design-slop detector (warn-only).")
    ap.add_argument("paths", nargs="*", help="UI source files to scan")
    ap.add_argument("--json", action="store_true", help="emit findings as JSON")
    ap.add_argument("--exit-code", action="store_true",
                    help="exit 1 if any finding (for tests/CI); default always 0")
    args = ap.parse_args(argv)

    all_rows = []
    total = 0
    for path in args.paths:
        findings, waivers, skipped = scan_file(path)
        for f in findings:
            all_rows.append({"file": path, "line": f.line, "rule": f.rule,
                             "message": RULE_MESSAGES.get(f.rule, ""), "snippet": f.snippet})
        total += len(findings)
        if not args.json and findings:
            print(f"⚠ design-slop: {len(findings)} finding(s) in {path}"
                  + (f" ({waivers} active waiver(s))" if waivers else ""), file=sys.stdout)
            for f in findings:
                print(f"  {path}:{f.line}: [{f.rule}] {RULE_MESSAGES.get(f.rule, '')}"
                      + (f"  — {f.snippet}" if f.snippet else ""), file=sys.stdout)
        elif not args.json and skipped and skipped not in ("not-a-ui-file",):
            print(f"slop-detect: skipped {path}: {skipped}", file=sys.stdout)

    if args.json:
        print(json.dumps({"findings": all_rows, "count": total}))

    if args.exit_code and total:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
