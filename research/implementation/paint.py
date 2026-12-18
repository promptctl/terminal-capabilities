"""M32.5. Only the private window is photographed. Save calibrated patch measurements."""
from itertools import product
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'foundations'))
import surface

ST = b'\x1b\\'
OSC = b'\x1b]4;67;'
ENTRY = rb'\x1b\]4;67;(rgb:[\da-fA-F]{4}/[\da-fA-F]{4}/[\da-fA-F]{4})(?:\x07|\x1b\\)'
REFS = ['112233','e8d8c8','123456','abcdef','c85060']


def frame(ordinal):
    def swatch(code):
        return b'\x1b[' + code + b'm     \x1b[0m'

    content = b'\x1b[0m\x1b[2J' + surface.CALIBRATION + b'\r\n'
    for code in (b'0', b'7', b'48;5;67', b'38;5;67;7', b'0'):
        content += swatch(code)
    for value in REFS:
        rgb = b';'.join(str(c).encode() for c in bytes.fromhex(value))
        content += swatch(b'48;2;' + rgb)
    for bit in f'{ordinal:06b}':
        content += b'\x1b[48;2;' + (b'255;255;255' if bit == '1' else b'0;0;0') + b'm '
    return content + b'\x1b[0mAFTER'


def screenshot(root):
    from PIL import Image
    path = root / 'frame.png'
    surface.control(root, 'screenshot', str(path))
    with Image.open(path) as capture:
        image = capture.convert('RGB')
    path.unlink()
    return image


def pixels(root):
    start = time.monotonic_ns()
    image = screenshot(root)
    x,y,w,h = surface.locate(image)

    def area(start, width):
        return image.crop((x+w*start,y+h,x+w*(start+width),y+2*h))

    patches = []
    for i in range(10):
        count, rgb = max(area(5*i,5).getcolors(5*w*h))
        patches.append([count,*rgb])
    return dict(dimensions=image.size, stripe=[x,y,w,h], reference=image.getpixel((x+w,y+h//2)),
                patches=patches, bits=[list(area(50+i,1).getpixel((w//2,h//2))) for i in range(6)],
                text=area(56,5).getextrema(), elapsed_ns=time.monotonic_ns()-start)


def defaults():
    return {str(n):surface.ask(b'\x1b]' + str(n).encode() + b';?' + ST,
        rb'\x1b\]1[01];rgb:[\da-fA-F/]+(?:\x07|\x1b\\)', .35) for n in (10,11)}


def observe(root, route, row):
    with surface.owner(row):
        row['kitten_sha256'] = surface.digest((root/'kitten').read_text())
        surface.emit(surface.CALIBRATION)
        ready = screenshot(root)
        row['ready'] = dict(dimensions=ready.size,stripe=surface.locate(ready))
        row['warmup'] = surface.ask(b'\x1b[3;7H\x1b[6n', rb'(?:\x1b\[\d+;\d+R)*', 1)
        if row['warmup']['reply'] != b'\x1b[3;7R'.hex():
            raise ValueError('cursor warmup')
        row['start'] = defaults()

        def sample(change=b''):
            return surface.ask(change + OSC + b'?' + ST, ENTRY, .3)

        def saved(entry):
            return OSC + re.fullmatch(ENTRY,bytes.fromhex(entry['reply']))[1] + ST

        row['factory'] = sample()
        ordinal = 0
        rows = row['trials'] = []
        matrix = list(product((False,True), ('none','different','same'), (False,True)))
        try:
            for interrupt,parent,refuse in matrix + [(True,'withheld',False)]:
                item = dict(interrupt=interrupt,parent=parent,refuse=refuse,stages={})
                rows.append(item)

                def show(name, change=b''):
                    nonlocal ordinal
                    ordinal += 1
                    stage = item['stages'][name] = {'entry':sample(change)}
                    raw = frame(ordinal)
                    stage['control'] = surface.ask(raw + b'\x1b[6n',rb'\x1b\[2;62R',.3)
                    stage['screen'] = pixels(root)
                    return stage['entry']

                initial = show('initial', OSC+b'#123456'+ST)
                show('preview', OSC+b'#abcdef'+ST)
                try:
                    if interrupt:
                        raise InterruptedError('preview')
                    item['exit'] = 'normal'
                except InterruptedError:
                    item['exit'] = 'interrupted'
                finally:
                    event = b'' if parent == 'none' else OSC + (b'#abcdef' if parent == 'same' else b'#c85060') + ST
                    show('before', event)
                    item['notified'] = parent in ('different','same')
                    request = b'' if item['notified'] else saved(initial)
                    item['attempt'] = request.hex()
                    show('final', b'' if refuse else request)
        finally:
            row['repair'] = sample(saved(row['factory']))
        row['end'] = defaults()


if __name__ == '__main__':
    surface.run('Q32.1','M32.5',observe,timeout=150)
