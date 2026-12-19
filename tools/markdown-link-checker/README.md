# Markdown Link Checker

A small, dependency-free command-line tool that checks local links in Markdown files.

## Features

- Checks inline Markdown links and image references.
- Skips external URLs, inline code, and fenced code blocks.
- Resolves relative paths, site-root paths, and percent-encoded filenames.
- Supports directory links when a <code>README.md</code> or <code>index.md</code> is present.
- Returns a non-zero exit code when a broken local link is found.
- Includes a standard-library test suite.

## Requirements

Python 3.10 or later. No third-party packages are required.

## Usage

Run from the repository root:

~~~bash
python tools/markdown-link-checker/markdown_link_checker.py --root .
~~~

Check specific files:

~~~bash
python tools/markdown-link-checker/markdown_link_checker.py --root . README.md tutorials/markdown-basics.md
~~~

Run the tests:

~~~bash
python -m unittest discover -s tools/markdown-link-checker -p "test_*.py" -v
~~~

## Scope

This tool validates local file targets. It deliberately does not make network requests or attempt to validate remote URLs or heading fragments.
