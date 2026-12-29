"""One-off: subset the source fonts into small WOFF2 files that the SVGs embed.

GitHub serves README SVGs through <img>, which cannot load web fonts, so each
SVG carries its fonts inline. The subsets are committed, so the daily build
needs no fontTools.

    pip install fonttools brotli
    python scripts/make_fonts.py <dir with the .ttf files>

Fonts are from github.com/google/fonts, all under the SIL Open Font License.
"""

import base64
import io
import json
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

OUT = Path(__file__).resolve().parent / "fonts"
TEXT = "".join(chr(c) for c in range(0x20, 0x7F)) + "·’‘“”—–…▸▌█→←↔✦°×⌁•│─┌┐└┘├┤★■✓✕▶●"

# key: (file, weight for variable fonts or None)
FONTS = {
    "grotesk": ("SpaceGrotesk[wght].ttf", 700),
    "jbmono": ("JetBrainsMono[wght].ttf", 500),
    "jbmono-bold": ("JetBrainsMono[wght].ttf", 800),
    "monoton": ("Monoton-Regular.ttf", None),
    "audiowide": ("Audiowide-Regular.ttf", None),
    "vt323": ("VT323-Regular.ttf", None),
    "iserif": ("InstrumentSerif-Regular.ttf", None),
    "iserif-italic": ("InstrumentSerif-Italic.ttf", None),
    "plex": ("IBMPlexMono-Regular.ttf", None),
    "plex-semi": ("IBMPlexMono-SemiBold.ttf", None),
    "sharetech": ("ShareTechMono-Regular.ttf", None),
    "chakra": ("ChakraPetch-Bold.ttf", None),
    "syne": ("Syne[wght].ttf", 800),
    "outfit": ("Outfit[wght].ttf", 400),
    "outfit-semi": ("Outfit[wght].ttf", 600),
    "archivo": ("ArchivoBlack-Regular.ttf", None),
    "spacemono": ("SpaceMono-Regular.ttf", None),
    "spacemono-bold": ("SpaceMono-Bold.ttf", None),
}


def main(src: Path) -> None:
    OUT.mkdir(exist_ok=True)
    meta = {}
    for key, (file, weight) in FONTS.items():
        font = TTFont(src / file)
        if weight is not None and "fvar" in font:
            font = instancer.instantiateVariableFont(font, {"wght": weight})
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga"]
        opts.name_IDs = []
        opts.notdef_outline = True
        sub = subset.Subsetter(opts)
        sub.populate(text=TEXT)
        sub.subset(font)
        cmap = font.getBestCmap()
        adv = font["hmtx"][cmap[ord("0")]][0] / font["head"].unitsPerEm
        buf = io.BytesIO()
        font.flavor = "woff2"
        font.save(buf)
        (OUT / f"{key}.woff2").write_bytes(buf.getvalue())
        hmtx, upm = font["hmtx"], font["head"].unitsPerEm
        widths = {ch: round(hmtx[cmap[ord(ch)]][0] / upm, 4) for ch in TEXT if ord(ch) in cmap}
        meta[key] = {"advance": round(adv, 4), "bytes": len(buf.getvalue()), "widths": widths}
        print(f"{key:16} {len(buf.getvalue()):>7} B  advance {adv:.3f}")
    (OUT / "meta.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
