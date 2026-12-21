#!/usr/bin/env python3
"""Copy the web game into the iOS app bundle folder (ios/Peakline/Web), working offline.

Run this after changing the game (../index.html or ../tex) and before building in Xcode:
    python3 ios/sync-web.py
It swaps the CDN script tags and Google Fonts link for the local copies in ios/vendor,
and fails if any other internet URL is still loaded by the page.
"""
import pathlib, re, shutil, sys

ios = pathlib.Path(__file__).resolve().parent
root = ios.parent
out = ios / 'Peakline' / 'Web'

html = (root / 'index.html').read_text(encoding='utf-8')

# 3D library from the bundled copy
html = html.replace('https://cdn.jsdelivr.net/npm/three@0.128.0/', 'vendor/three/')
# fonts: drop Google Fonts preconnects and stylesheet, use bundled fonts
html = re.sub(r'<link rel="preconnect"[^>]*>\n?', '', html)
html = re.sub(r'<link href="https://fonts\.googleapis\.com/[^"]*" rel="stylesheet">',
              '<link href="vendor/fonts/fonts.css" rel="stylesheet">', html)
# web-app manifest and touch icons are not used inside the app
html = re.sub(r'<link rel="(apple-touch-icon|icon|manifest)"[^>]*>\n?', '', html)

remote = re.findall(r'(?:src|href)="(https?://[^"]+)"', html)
if remote:
    sys.exit('sync-web: page still loads remote files: ' + ', '.join(remote))

if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
(out / 'index.html').write_text(html, encoding='utf-8')
shutil.copytree(root / 'tex', out / 'tex')
shutil.copytree(root / 'models', out / 'models')
shutil.copytree(ios / 'vendor', out / 'vendor')
# Every local file the page references must exist, or the app hangs on the loading screen.
refs = set(re.findall(r'(?:src|href)="([^"#:]+)"', html))
for css in out.rglob('*.css'):
    refs |= {str((css.parent / u).relative_to(out)) for u in re.findall(r'url\(["\']?([^"\')]+)', css.read_text())}
refs |= set(re.findall(r"['\"]((?:tex|models)/[^'\"]+)['\"]", html))
missing = sorted(r for r in refs if '${' not in r and not (out / r).is_file())
if missing:
    sys.exit('sync-web: missing files referenced by the page: ' + ', '.join(missing))
files = sorted(p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file())
print(f'sync-web: wrote {len(files)} files to {out.relative_to(root)}')
