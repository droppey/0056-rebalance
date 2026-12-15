"""Build site/fonts/headline.woff2: Noto Serif TC Bold cut down to the headline's characters.

Run it again whenever the headline in site/index.html changes (tests/test_site.py checks this):

    uv run --no-project --with fonttools --with brotli python tools/headline_font.py C:/Windows/Fonts/NotoSerifTC-VF.ttf

The source is the variable Noto Serif TC (SIL Open Font License 1.1); the subset keeps its name
table, so the copyright and license notice travel inside the font file.
"""
import re
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[1]
html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
chars = "".join(sorted(set(re.search(r'<h1 class="headline">(.*?)</h1>', html, re.S).group(1))))

font = instantiateVariableFont(TTFont(sys.argv[1]), {"wght": 700})
options = subset.Options(name_IDs=["*"], name_languages=["*"], layout_features=["*"])
subsetter = subset.Subsetter(options)
subsetter.populate(text=chars)
subsetter.subset(font)
font.flavor = "woff2"

out = ROOT / "site" / "fonts"
out.mkdir(exist_ok=True)
font.save(out / "headline.woff2")
(out / "headline-chars.txt").write_text(chars, encoding="utf-8")
print(f"{len(chars)} characters, {(out / 'headline.woff2').stat().st_size} bytes")
