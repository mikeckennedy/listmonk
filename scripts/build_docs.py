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
from urllib.parse import urljoin

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent  # holds pyproject.toml
SITE = REPO_ROOT / 'docs-source' / '_site'
DEST = REPO_ROOT / 'docs'
REDIRECTS = REPO_ROOT / 'docs-source' / 'redirects'
GUIDE = REPO_ROOT / 'docs-source' / 'user_guide'
RECIPES = REPO_ROOT / 'docs-source' / 'recipes'
SKILL = REPO_ROOT / 'docs-source' / 'skills' / 'listmonk' / 'SKILL.md'
CONFIG = yaml.safe_load((REPO_ROOT / 'docs-source' / 'great-docs.yml').read_text())
SITE_URL = CONFIG['site_url'].rstrip('/') + '/'

# The banners Great Docs puts above each part of llms-full.txt; the recipes one is ours.
GUIDE_BANNER = 'This is the User Guide documentation for the package.'
RECIPES_BANNER = 'This is the Recipes documentation for the package.'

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
    if missing:
        print(f'build output is missing required files: {", ".join(missing)}', file=sys.stderr)
        return 1

    # Finish the site in _site/, which every build regenerates, so a step that fails leaves the
    # published docs/ as it was rather than half finished.
    finish_llms_full(SITE / 'llms-full.txt')
    finish_llms_txt(SITE / 'llms.txt')
    restore_skill_braces()

    if DEST.exists():
        shutil.rmtree(DEST)
    shutil.copytree(SITE, DEST)

    # A page that moved keeps its old URL as a small redirect page. Great Docs has no redirect
    # support, so these are plain HTML files copied over the built site.
    shutil.copytree(REDIRECTS, DEST, dirs_exist_ok=True)

    print(f'Mirrored -> {DEST} ({sum(1 for p in DEST.rglob("*") if p.is_file())} files)')
    return 0


def finish_llms_full(llms_full: Path) -> None:
    text = unescape_go_braces(llms_full.read_text())
    if RECIPES_BANNER in text:
        raise SystemExit('llms-full.txt already has the recipes; rebuild so Great Docs writes it fresh')
    guide_start = text.index(GUIDE_BANNER)
    reference, guide = text[:guide_start], text[guide_start:]

    # Great Docs leaves some guide pages untitled here (Getting started, whose body opens with
    # a heading), so that page reads as part of the one before it. Give every page its title.
    guide = title_guide_pages(guide)

    # Recipes are a custom section, which Great Docs leaves out of llms-full.txt. Append the
    # built Markdown of each recipe, where Quarto has already rendered the braces, in order,
    # titled like the guide pages.
    rule = '-' * 70
    recipes = [f'\n\n{rule}\n{RECIPES_BANNER}\n{rule}\n']
    for _, name in recipe_pages():
        page = (SITE / 'recipes' / f'{name}.md').read_text().strip()
        recipes.append('\n###' + page.removeprefix('#') + '\n')

    # The file sits at the site root, but its links are copied from pages in other folders, and
    # the guide's point at .qmd sources that are never published. Make them absolute.
    llms_full.write_text(
        absolute_links(reference, 'reference/')
        + absolute_links(guide.rstrip('\n'), 'user-guide/')
        + absolute_links('\n'.join(recipes), 'recipes/')
    )


def unescape_go_braces(text: str) -> str:
    # Great Docs copies the user guide into llms-full.txt from the .qmd sources, which write
    # inline Go template syntax as `{{{ x }}}` so that Quarto renders `{{ x }}` (see CLAUDE.md).
    # Agents read this file as-is, so undo the escape there, and only in such spans.
    return re.sub(r'`\{\{\{([^`{}]*)\}\}\}`', r'`{{\1}}`', text)


def title_guide_pages(guide: str) -> str:
    # Great Docs copies each page's body without its title, so find a page by the first two
    # lines of its body, at the start of a line, searching on from where the last page began.
    position = 0
    for stem in guide_pages():
        meta, body = frontmatter(GUIDE / f'{stem}.qmd')
        opening = '\n'.join(unescape_go_braces(body).strip().split('\n')[:2])
        found = guide.find('\n' + opening, position)
        if found < 0:
            raise SystemExit(f'llms-full.txt: could not find where {stem}.qmd starts, to check its title')
        found += 1
        title = f'### {meta["title"]}'
        previous = guide[:found].rstrip().splitlines()[-1]
        if not re.fullmatch(r'#{1,4} ' + re.escape(meta['title']), previous, re.IGNORECASE):
            guide = f'{guide[:found]}{title}\n\n{guide[found:]}'
            found += len(title) + 2
        position = found + len(opening)
    return guide


def absolute_links(text: str, folder: str) -> str:
    def rewrite(match: re.Match[str]) -> str:
        target = match.group(1)
        if re.match(r'[A-Za-z][A-Za-z+.-]*:|#|/', target):
            return match.group(0)
        path, _, anchor = target.partition('#')
        url = urljoin(SITE_URL + folder, path)
        # A guide link names a .qmd source, a recipe link a built .md copy; both are published
        # as .html. A .md file that is published as itself (skill.md) keeps its name.
        page = url.removeprefix(SITE_URL)
        if page.endswith('.qmd') or (page.endswith('.md') and not (SITE / page).is_file()):
            url = url.rsplit('.', 1)[0] + '.html'
        return f']({url}#{anchor})' if anchor else f']({url})'

    # Leave fenced code alone: Python such as handlers[kind](payload) looks like a link.
    parts = re.split(r'(^```.*?^```)', text, flags=re.MULTILINE | re.DOTALL)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r'\]\(([^)\s]+)\)', rewrite, parts[i])
    return ''.join(parts)


def finish_llms_txt(llms_txt: Path) -> None:
    # Great Docs lists only the API reference in llms.txt. Put the guide and the recipes first,
    # since they are where an agent should start, and the full file and the skill at the end.
    guide = [entry(GUIDE / f'{stem}.qmd', f'user-guide/{stem}.html') for stem in guide_pages()]
    recipes = [entry(source, f'recipes/{name}.html') for source, name in recipe_pages()]
    added = '### User Guide\n\n' + '\n'.join(guide) + '\n\n### Recipes\n\n' + '\n'.join(recipes) + '\n\n'
    optional = (
        '\n## Optional\n\n'
        f'- [Full documentation]({SITE_URL}llms-full.txt): The API reference, user guide, and recipes in one file\n'
        f'- [Agent skill]({SITE_URL}skill.md): Rules, gotchas, and a decision table for writing code with listmonk\n'
    )

    text = llms_txt.read_text()
    if text.count('## Docs\n\n') != 1:
        raise SystemExit('llms.txt: expected one "## Docs" section to add the guide and recipes to')
    llms_txt.write_text(text.replace('## Docs\n\n', '## Docs\n\n' + added).rstrip('\n') + '\n' + optional)


def entry(source: Path, path: str) -> str:
    meta, _ = frontmatter(source)
    description = ' '.join(str(meta['description']).split())
    return f'- [{meta["title"]}]({SITE_URL}{path}): {description}'


def guide_pages() -> list[str]:
    # The sidebar order from great-docs.yml, as source file stems.
    return [Path(page).stem for section in CONFIG['user_guide'] for page in section['contents']]


def recipe_pages() -> list[tuple[Path, str]]:
    # Each recipe's source and published name. The numeric prefixes set the sidebar order, and
    # Great Docs drops them from the output: 01-signup-form.qmd is published as signup-form.html.
    return [(source, re.sub(r'^\d+-', '', source.stem)) for source in sorted(RECIPES.glob('*.qmd'))]


def frontmatter(source: Path) -> tuple[dict[str, str], str]:
    _, meta, body = source.read_text().split('---\n', 2)
    return yaml.safe_load(meta), body


def restore_skill_braces() -> None:
    # The Skills page shows SKILL.md inside a code block, yet Quarto still strips one brace from
    # its inline Go template spans, so `{{ .Tx.Data.key }}` shows as `{ .Tx.Data.key }`. SKILL.md
    # can't use the three-brace escape, since agents read it verbatim, so put each of its spans
    # back on the page, its Markdown copy, and the search index.
    spans = set(re.findall(r'`\{\{([^`{}]*)\}\}`', SKILL.read_text()))
    for page in ('skills.html', 'skills.md', 'search.json'):
        path = SITE / page
        text = path.read_text()
        for inner in spans:
            for form in {inner, html.escape(inner), inner.replace('"', '\\"')}:
                text = text.replace(f'`{{{form}}}`', f'`{{{{{form}}}}}`')
        path.write_text(text)


if __name__ == '__main__':
    raise SystemExit(main())
