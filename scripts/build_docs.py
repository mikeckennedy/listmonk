#!/usr/bin/env python3
"""Build the docs and mirror the static site into the committed repo-root docs/ folder.

The docs sources (great-docs.yml, user_guide/, recipes/, skills/, assets/) live in docs-source/. Great
Docs writes its output to docs-source/_site/, which is ephemeral (gitignored and regenerated
each build). The site we actually
publish lives in a committed repo-root docs/ folder that the server serves via nginx after
a `git pull`. This script runs the build and then fully replaces docs/ with the fresh
_site/ so the two never drift.

Run it with the project's venv Python, with a GitHub token so the changelog page isn't cut short
by the anonymous API rate limit:

    GH_TOKEN=$(gh auth token) ./venv/bin/python scripts/build_docs.py
"""

from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent  # holds pyproject.toml
SITE = REPO_ROOT / 'docs-source' / '_site'
DEST = REPO_ROOT / 'docs'
REDIRECTS = REPO_ROOT / 'docs-source' / 'redirects'
RECIPES = REPO_ROOT / 'docs-source' / 'recipes'
SKILL = REPO_ROOT / 'docs-source' / 'skills' / 'listmonk' / 'SKILL.md'

# Files the published site must contain for agents and crawlers; see docs-source/great-docs.yml.
REQUIRED_OUTPUTS = (
    'llms.txt',
    'llms-full.txt',
    'skill.md',
    '.well-known/agent-skills/index.json',
    '.well-known/agent-skills/listmonk/SKILL.md',
    'robots.txt',
    'sitemap.xml',
    'user-guide/getting-started.html',
)


def main() -> int:
    # Prefer the great-docs next to the Python running this script (the venv), so the
    # build uses the same interpreter where `listmonk` is importable for introspection.
    great_docs = Path(sys.executable).with_name('great-docs')
    cmd = [str(great_docs) if great_docs.exists() else 'great-docs', 'build', '--config', 'docs-source/great-docs.yml']
    if subprocess.run(cmd, cwd=REPO_ROOT).returncode != 0:
        return 1

    if not SITE.is_dir():
        print(f'build output missing: {SITE}', file=sys.stderr)
        return 1

    # Great Docs reports success even when it could not produce the agent-facing files
    # (for example, llms-full.txt is skipped with a one-line notice if the package fails
    # to import in the build environment). Refuse to publish a site without them.
    missing = [name for name in REQUIRED_OUTPUTS if not (SITE / name).is_file()]
    # The finishing steps below read each recipe's built Markdown, so check for it now, before
    # docs/ is replaced, rather than fail halfway through with a half-finished site.
    missing += [f'recipes/{name}.md' for name in recipe_names() if not (SITE / 'recipes' / f'{name}.md').is_file()]
    if missing:
        print(f'build output is missing required files: {", ".join(missing)}', file=sys.stderr)
        return 1

    if DEST.exists():
        shutil.rmtree(DEST)
    shutil.copytree(SITE, DEST)

    # A page that moved keeps its old URL as a small redirect page. Great Docs has no redirect
    # support, so these are plain HTML files copied over the built site.
    shutil.copytree(REDIRECTS, DEST, dirs_exist_ok=True)

    finish_llms_full(DEST / 'llms-full.txt')
    restore_skill_braces()
    print(f'Mirrored -> {DEST} ({sum(1 for p in DEST.rglob("*") if p.is_file())} files)')
    return 0


def recipe_names() -> list[str]:
    # The source files' numeric prefixes set the sidebar order, and Great Docs drops them from
    # the output names: 01-signup-form.qmd is published as recipes/signup-form.html and .md.
    return [re.sub(r'^\d+-', '', source.stem) for source in sorted(RECIPES.glob('*.qmd'))]


def finish_llms_full(llms_full: Path) -> None:
    text = llms_full.read_text()

    # Great Docs copies the user guide into llms-full.txt from the .qmd sources, which write
    # inline Go template syntax as `{{{ x }}}` so that Quarto renders `{{ x }}` (see CLAUDE.md).
    # Agents read this file as-is, so undo the escape there, and only in such spans.
    text = re.sub(r'`\{\{\{([^`{}]*)\}\}\}`', r'`{{\1}}`', text)

    # Recipes are a custom section, which Great Docs leaves out of llms-full.txt. Append the
    # built Markdown of each recipe, where Quarto has already rendered the braces, in order,
    # titled like the guide pages.
    rule = '-' * 70
    recipes = [f'\n\n{rule}\nThis is the Recipes documentation for the package.\n{rule}\n']
    for name in recipe_names():
        page = (DEST / 'recipes' / f'{name}.md').read_text().strip()
        recipes.append('\n###' + page.removeprefix('#') + '\n')

    llms_full.write_text(text.rstrip('\n') + '\n'.join(recipes))


def restore_skill_braces() -> None:
    # The Skills page shows SKILL.md inside a code block, yet Quarto still strips one brace from
    # its inline Go template spans, so `{{ .Tx.Data.key }}` shows as `{ .Tx.Data.key }`. SKILL.md
    # can't use the three-brace escape, since agents read it verbatim, so put each of its spans
    # back on the page, its Markdown copy, and the search index.
    spans = set(re.findall(r'`\{\{([^`{}]*)\}\}`', SKILL.read_text()))
    for page in ('skills.html', 'skills.md', 'search.json'):
        path = DEST / page
        text = path.read_text()
        for inner in spans:
            for form in {inner, html.escape(inner), inner.replace('"', '\\"')}:
                text = text.replace(f'`{{{form}}}`', f'`{{{{{form}}}}}`')
        path.write_text(text)


if __name__ == '__main__':
    raise SystemExit(main())
