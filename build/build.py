#!/usr/bin/env python3
"""Generate the Rakazo plugin (plugin.json + skills/) from ../scavio-skills, which is itself
generated from ../openclaw (CLAUDE.md 5a-3). Never hand-edit skills/ or plugin.json.

One Rakazo skill per category in build/categories.json. Each skill is build/category.md with
the platform table filled in, plus references/<slug>.md = the platform skill body from
scavio-skills, byte for byte except that scavio.dev links are re-tagged
utm_source=rakazo&utm_medium=plugin&utm_campaign=<skill name>.

Rakazo's importer limits (packages/adapters/src/integrations/plugin-connectors.ts) are checked
here so a build that would be refused on import fails now instead:
  plugin: 200 files, 4,000,000 bytes, 100,000 bytes per file
  skill:  40 companion files, 400,000 companion bytes; name <= 80, description <= 2000

Usage: python3 build/build.py [--check]
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKILLS_REPO = os.path.join(ROOT, "..", "scavio-skills")
sys.path.insert(0, SKILLS_REPO)
import build as sk  # noqa: E402  (scavio-skills/build.py)

VERSION = "1.0.0"
MAX_FILES, MAX_BYTES, MAX_FILE = 200, 4_000_000, 100_000
MAX_COMPANIONS, MAX_COMPANION_BYTES = 40, 400_000


def retag(text: str, campaign: str) -> str:
    sk.UTM = "utm_source=rakazo&utm_medium=plugin&utm_campaign={slug}"
    return sk.retag(text, campaign)


def yaml_scalar(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def generate() -> dict:
    cfg, staged, problems = sk.stage()
    if problems:
        raise SystemExit("scavio-skills problems: " + "; ".join(problems))
    by_platform = {n["platform"]: n for n in cfg["naming"]}
    cats = json.load(open(os.path.join(HERE, "categories.json")))["skills"]
    tpl = open(os.path.join(HERE, "category.md")).read()

    files = {}
    for c in cats:
        name, desc = c["name"], c["description"]
        if len(name) > 80 or len(desc) > 2000:
            raise SystemExit(f"{name}: name or description too long")
        rows = ["| Platform | Reference | Endpoints | Credits per call |", "|---|---|---|---|"]
        for p in c["platforms"]:
            n = by_platform[p]
            rows.append(f"| {p} | [{n['slug']}](references/{n['slug']}.md) | {n['endpoints']} | {n['credits']} |")
            files[f"skills/{name}/references/{n['slug']}.md"] = retag(sk.body_of(staged[n["slug"]]), name)
        text = (tpl.replace("{{NAME}}", name).replace("{{DESCRIPTION}}", yaml_scalar(desc))
                .replace("{{TITLE}}", c["title"]).replace("{{PLATFORMS}}", "\n".join(rows)))
        files[f"skills/{name}/SKILL.md"] = retag(text, name)

    platforms = sum(len(c["platforms"]) for c in cats)
    files["plugin.json"] = json.dumps({
        "$schema": "https://agent-plugins.org/schemas/1.1.0/plugin.schema.json",
        "name": "scavio",
        "version": VERSION,
        "description": (f"Live web data for your bots: Google search, Maps and Shopping, prices and stock at "
                        f"US retailers, TikTok and YouTube, and real estate listings, as structured JSON "
                        f"through one Scavio API key. {len(cats)} skills, {platforms} platforms."),
        "author": {"name": "Scavio LLC", "email": "hello@scavio.dev", "url": "https://scavio.dev"},
        "homepage": "https://scavio.dev/?utm_source=rakazo&utm_medium=plugin&utm_campaign=plugin-manifest",
        "repository": "https://github.com/scavio-ai/rakazo-scavio",
        "license": "MIT",
        "keywords": ["scavio", "web-search", "google-search", "serp", "web-scraping", "price-tracking",
                     "ecommerce", "amazon", "walmart", "tiktok", "youtube", "real-estate", "zillow"],
    }, indent=2) + "\n"
    return files


def check_limits(files: dict) -> None:
    sizes = {p: len(t.encode()) for p, t in files.items()}
    errs = []
    if len(files) > MAX_FILES:
        errs.append(f"{len(files)} files > {MAX_FILES}")
    if sum(sizes.values()) > MAX_BYTES:
        errs.append(f"{sum(sizes.values())} bytes > {MAX_BYTES}")
    errs += [f"{p}: {s} bytes > {MAX_FILE}" for p, s in sizes.items() if s > MAX_FILE]
    skills = {p.split("/")[1] for p in files if p.startswith("skills/")}
    for s in sorted(skills):
        comp = [p for p in files if p.startswith(f"skills/{s}/") and not p.endswith(f"{s}/SKILL.md")]
        b = sum(sizes[p] for p in comp)
        if len(comp) > MAX_COMPANIONS or b > MAX_COMPANION_BYTES:
            errs.append(f"{s}: {len(comp)} references, {b} bytes")
        print(f"  {s}: {len(comp)} references, {b:,} bytes")
    print(f"  total: {len(files)} files, {sum(sizes.values()):,} bytes")
    if errs:
        raise SystemExit("OVER RAKAZO LIMITS: " + "; ".join(errs))


def main() -> int:
    files = generate()
    check_limits(files)
    if "--check" in sys.argv:
        drift = [p for p, t in files.items()
                 if not os.path.exists(os.path.join(ROOT, p)) or open(os.path.join(ROOT, p)).read() != t]
        have = set()
        for base, _, fs in os.walk(os.path.join(ROOT, "skills")):
            have |= {os.path.relpath(os.path.join(base, f), ROOT) for f in fs}
        extra = sorted(have - set(files))
        if drift or extra:
            print(f"DRIFT: {len(drift)} changed {drift[:5]}, {len(extra)} orphaned {extra[:5]}")
            return 1
        print("up to date")
        return 0
    shutil.rmtree(os.path.join(ROOT, "skills"), ignore_errors=True)
    for p, t in files.items():
        os.makedirs(os.path.dirname(os.path.join(ROOT, p)) or ROOT, exist_ok=True)
        open(os.path.join(ROOT, p), "w").write(t)
    print(f"built {len(files)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
