"""Record nominal coverage separately from Chrome's fallback rendering."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import unicodedata
import fontTools
from fontTools.ttLib import TTFont

faces = []
for relative in ['Menlo.ttc', 'Supplemental/Arial Unicode.ttf']:
    path = Path('/System/Library/Fonts')/relative
    with TTFont(path, fontNumber=0) as font:
        cmap = font.getBestCmap()
        faces.append(dict(family=font['name'].getDebugName(1), full=font['name'].getDebugName(4),
                          digest=sha256(path.read_bytes()).hexdigest(), file=relative,
                          glyphs={s: font.getGlyphID(cmap[ord(s)]) if ord(s) in cmap else None
                                  for s in 'x\u0378\u0379س\ufeb3\ufeb2'}))
assert unicodedata.normalize('NFKC', '\ufeb3\ufeb2') == 'سس'
print(json.dumps(dict(system=platform.platform(), fonttools=fontTools.__version__, faces=faces)))
