"""Build www/ for the APK: copy the app and every CDN asset so it runs offline."""
import pathlib
import re
import shutil
import urllib.request

SOURCE = "Madrasa Nu'man bin Thabit (RA) - Management System.html"
WWW = pathlib.Path("www")
VENDOR = WWW / "vendor"
MODULES = pathlib.Path("node_modules")
FONTS = {
    "amiri": (400, 700),
    "inter": (400, 500, 600, 700),
    "noto-nastaliq-urdu": (400, 600, 700),
    "noto-naskh-arabic": (400, 500, 600, 700),
}

VENDOR.mkdir(parents=True, exist_ok=True)
html = pathlib.Path(SOURCE).read_text(encoding="utf-8")


def replace(pattern, new):
    global html
    html, count = re.subn(pattern, lambda _: new, html)
    if count != 1:
        raise SystemExit(f"Expected one match for {pattern}, found {count}")


request = urllib.request.Request("https://cdn.tailwindcss.com/3.4.16", headers={"User-Agent": "curl/8"})
(VENDOR / "tailwind.js").write_bytes(urllib.request.urlopen(request, timeout=60).read())
replace(r'<script src="https://cdn\.tailwindcss\.com"></script>', '<script src="vendor/tailwind.js"></script>')

shutil.copy(MODULES / "chart.js/dist/chart.umd.js", VENDOR / "chart.js")
replace(r'<script src="https://cdn\.jsdelivr\.net/npm/chart\.js"></script>', '<script src="vendor/chart.js"></script>')

awesome = MODULES / "@fortawesome/fontawesome-free"
shutil.copytree(awesome / "webfonts", VENDOR / "fontawesome/webfonts", dirs_exist_ok=True)
(VENDOR / "fontawesome/css").mkdir(parents=True, exist_ok=True)
shutil.copy(awesome / "css/all.min.css", VENDOR / "fontawesome/css/all.min.css")
replace(r'<link rel="stylesheet" href="https://cdnjs\.cloudflare\.com/[^"]*all\.min\.css">',
        '<link rel="stylesheet" href="vendor/fontawesome/css/all.min.css">')

links = []
for name, weights in FONTS.items():
    package = MODULES / "@fontsource" / name
    target = VENDOR / "fonts" / name
    shutil.copytree(package / "files", target / "files", dirs_exist_ok=True)
    for weight in weights:
        shutil.copy(package / f"{weight}.css", target / f"{weight}.css")
        links.append(f'<link rel="stylesheet" href="vendor/fonts/{name}/{weight}.css">')
html = re.sub(r'\s*<link rel="preconnect"[^>]*>', "", html)
replace(r'<link href="https://fonts\.googleapis\.com/css2[^>]*>', "\n    ".join(links))

leftover = re.findall(r'(?:src|href)="https?://[^"]*', html)
if leftover:
    raise SystemExit(f"Online links still present: {leftover}")
(WWW / "index.html").write_text(html, encoding="utf-8")
print("www/ ready for offline use")
