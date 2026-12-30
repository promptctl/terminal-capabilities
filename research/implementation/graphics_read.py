"""Compare installed graphics decisions with independently decoded receiver evidence."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from graphics import FILES
from kitty_scroll_read import read as kitty_placements
from previews_read import read as preview_pixels
from session_records import inputs, load, report, require


def choice(value, operation, usable):
    return value == dict(kind='preview',operation=operation,index=0) if usable else value['kind']=='text'


def compare(cases, sixel, kitty, inline):
    six = preview_pixels(sixel)
    ink = preview_pixels(inline)
    raster = kitty_placements(kitty)
    six_choices = {row['name']:row for row in cases['sixels']}
    require(len(cases['sixels']) == len(six_choices) and set(six_choices) == set(six), 'Sixel cases')
    require('excluded' not in raster['surfaces']['quartz'], 'independent Kitty raster excluded')
    require('excluded' not in raster['surfaces']['kitty'], 'input Kitty raster excluded')
    checks = {}
    for name, measured in six.items():
        result = six_choices[name]
        first, refresh, scroll, resized = measured['boxes']
        if first:
            require(refresh == first and resized and first[4:] == resized[4:] == (432,432), 'calibrated Sixel')
        placed = first is not None
        followed = placed and scroll is not None and first[1]-scroll[1]==24
        moving = (36,168,72,192,432,432)
        fixed = (0,0,36,24,432,432)
        expected = {'enabled':[moving,moving,(36,144,72,168,432,432),moving], 'fixed':[fixed,fixed,None,fixed]}
        checks['sixel '+name] = (measured['boxes'] == expected.get(name,[None]*4) and
            choice(result['placement'],'image.sixel',placed) and choice(result['scroll'],'image.sixel',followed) and
            result['advertised'] == (name!='disabled') and
            result['path'] == ('blocked' if name=='filter' else 'delivered'))
    require([row['name'] for row in cases['kittens']] == ['normal','quiet'], 'Kitty cases')
    for result in cases['kittens']:
        key = result['name']
        current = raster['surfaces']['quartz'][key]
        checks['kitty '+key] = (
            choice(result['preview'],'image.kitty.inline',current['placed']=='placed') and
            result['scroll'] == (current['scrolled']=='scrolled') and result['removed'] == (current['deleted']=='absent') and
            result['replyOnly']['kind']=='text' and result['foreign'] is None and result['animation']=='unknown')
        received = raster['replies'][key]['query']
        checks['kitty attribution '+key] = result['correct'] == (dict(id=72,code='OK',result='ok') if received else None)
    parts = {row['name']:row for row in cases['parts']}
    require(set(parts) == set(ink)-{'download'} and len(parts)==len(cases['parts']), 'inline cases')
    require(ink['cell']['boxes'][0] == ink['joined']['boxes'][0], 'same assembled raster')
    for name, row in parts.items():
        positive = ink[name]['boxes'][0] is not None
        cell = (36,144,84,192,1152,1152)
        pixel = (36,168,72,192,432,432)
        expected = {'cell':[cell,cell,(36,120,84,168,1152,1152),(36,168,84,216,1152,1152)],
                    'pixel':[pixel,pixel,(36,144,72,168,432,432),pixel]}
        expected['joined'] = expected['cell']
        operation = 'image.iterm.'+('multipart' if name=='joined' else 'single')
        checks['inline '+name] = (ink[name]['boxes']==expected.get(name,[None]*4) and choice(row['plan'],operation,positive) and
            row['assembly']==('supported' if name=='joined' else 'unknown'))
    return checks


def read(record):
    version = record['package']
    require(version in ('0.53.0','0.53.1'), 'archive version')
    source = inputs(record,'Q10.1','M10.5b','graphics',FILES,version,'D10.1.md',dispatcher=False)
    return compare(record['cases'], *source)


if __name__ == '__main__':
    report(read(load('E163d')))
