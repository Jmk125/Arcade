"""Cosmetic trooper sprites, drawn facing north."""
import pygame as pg
NAMES = ['VANGUARD', 'WRAITH', 'BULWARK', 'HORNET', 'PATCH', 'GECKO']
HELMETS = [['..kkkkkk..', '.kttttttk.', 'kkiiiiivkk', 'kwkkkkkkwk', 'kwwwwwwwwk', 'kswwttwwsk', '.kssddssk.', '..kkkkkk..'], ['...kkkk...', '..kttttk..', '.kdkrrkdk.', 'kdkrrrrkdk', 'kdkkiikkdk', 'kddkkkkddk', 'kmdmddmdmk', '.kkmmmmkk.', '...kkkk...'], ['.kkkkkkkk.', 'kmmmmmmsmk', 'kkggggggkk', 'kmkgkkgkmk', 'kskkkkkssk', 'kmsttttsmk', 'kmmddddmmk', '.kkkkkkkk.'], ['k..kkkk..k', 'kgkggggkgk', 'kgkkkkkkgk', 'kkiikkiikk', '.kvvkkvvk.', '.kgkggkgk.', '.kdggggdk.', '..kkggkk..', '....kk....'], ['..kkkkkk..', '.kwwwwwwk.', 'kkiiiiivkk', 'kwwkkkkwwk', 'kwwrwwrwwk', 'kswrrrrwsk', '.kswrrwsk.', '..kssssk.', '...kkkk...'], ['.kk....kk.', 'klgkkkkglk', 'klkllllklk', 'kkllllllkk', 'klkkllkklk', 'kllkkkkllk', '.kellllek.', '..keeeek..', '...kkkk...']]

def sprite(n, team, step=0):
    s = pg.Surface((20, 21), pg.SRCALPHA)
    pal = dict(k='#090e20', m='#334157', s='#8ba3b8', w='#eef7ed', i='#8dffff', v='#1aa3bd', g='#ffbf34', r='#ff425f', l='#a0ed5d', e='#389968', t=team, d=tuple((int(v * 0.53) for v in team)))

    def b(x, y, w, h, c):
        s.fill(pal[c], (x, y, w, h))

    def art(x, y, rows):
        for j, row in enumerate(rows):
            for u, c in enumerate(row):
                if c != '.':
                    b(x + u, y + j, 1, 1, c)
    for x in (5, 11):
        leg = int(step) % 2 if x == 5 else 1 - int(step) % 2
        b(x, 13, 4, 6 + leg, 'k')
        b(x + 1, 14 + leg, 2, 4, 'm')
        b(x + 1, 16 + leg, 2, 1, 's')
    if n == 1:
        art(2, 12, ['.kkkkkkkkkkk.', 'kddtttttdddk.', 'kmmddttddmdk.', 'kmmmdmddmmddk', 'kdmdmmmdmmmkk', 'kmdkmmmkmdk..', 'kk.kmmk.kk...', '...kkk.......'])
    b(4, 7, 12, 9, 'k')
    b(5, 9, 10, 6, 'd')
    b(6, 12, 8, 2, 't')
    for x in (2, 13):
        b(x, 7, 5, 7, 'k')
        b(x + 1, 8, 3, 4, 't')
        b(x + 1, 8, 3, 1, 'w')
        b(x + 1, 12, 3, 1, 'd')
    if n == 2:
        for x in (0, 13):
            b(x, 6, 7, 9, 'k')
            b(x + 1, 7, 5, 6, 'm')
            b(x + 1, 7, 5, 1, 's')
            b(x + 1, 9, 5, 3, 't')
            b(x + 2, 12, 3, 1, 'g')
    if n == 3:
        for x in (1, 14):
            art(x, 11, ['.kkk.', 'ksssk', 'ktvtk', 'kmvmk', 'kmvmk', '.kik.', '..k..'])
    if n == 4:
        art(2, 12, ['kkkkkk', 'krwwrk', 'krrrrk', 'krrrrk', 'kwrrwk', 'kssssk', 'kkkkkk'])
    if n == 5:
        art(1, 8, ['kkk.', 'kllk', 'kelk', 'keek', 'kkek', '.klk', '..kk'])
    art(15, 0, ['.kkk.', '.ksk.', '.kmk.', 'kkkkk', 'ksmmk', 'ksmtk', 'kmmtk', 'kmmtk', 'kkmmk', 'ktkmk', 'kddkk', '.kkk.'])
    if n == 1:
        b(2, 4, 1, 5, 'k')
        b(2, 3, 1, 2, 'r')
    art(4, 4, HELMETS[n])
    b(7, 14, 5, 3, 'k')
    b(8, 15, 3, 1, 'g' if n == 2 else 't')
    return s


def draw_roster(canvas, renderer, suits, ready, humans, t):
    from game import Player
    colors = Player.COLORS
    count = 2 if humans == 2 or ready[1] else 1
    canvas.fill('#080f1d')

    def label(text, size, color, x, y):
        renderer.fonts.text(canvas, text, size, color, (x, y), 'mc', False)

    label('BUG OFF!', 20, (255, 226, 106), 116, 34)
    label('CHOOSE YOUR TROOPER', 20, (239, 248, 255), 480, 34)
    label('SAME STATS', 12, (144, 191, 213), 837, 34)
    for n, name in enumerate(NAMES):
        x, y = 30 + 304*(n%3), 68 + 180*(n//3)
        selected = [i for i in range(count) if suits[i] == n]
        rect = pg.Rect(x, y, 292, 168)
        canvas.fill('#233954' if selected else '#162942', rect)
        pg.draw.rect(canvas, '#344a63', rect, 2)
        for u in range(x+16, x+289, 16):
            for v in range(y+39, y+160, 16):
                canvas.fill('#2b4665', (u, v, 2, 2))
        label('0'+str(n+1), 12, (126, 190, 224), x+30, y+21)
        label(name, 16, (240, 249, 255), x+146, y+21)
        for j, i in enumerate(selected):
            pg.draw.rect(canvas, colors[i], rect.inflate(-8*j, -8*j), 3)
            tag = 'CPU' if i >= humans else 'P'+str(i+1)
            label(tag, 12, colors[i], x+44+204*i, y+100)
        for j, i in enumerate(selected or [0]):
            key = ('ui', 'suit', n, i)
            if key not in renderer.cache:
                renderer.cache[key] = pg.transform.scale(sprite(n, colors[i]), (110, 115))
            center = x+146 if len(selected)<2 else x+98+96*j
            canvas.blit(renderer.cache[key], (center-55, y+39))

    for i in range(count):
        x = 480 if count == 1 else 250+460*i
        tag = 'CPU' if i >= humans else 'P'+str(i+1)
        state = 'READY' if ready[i] else 'SELECTING'
        img = renderer.player_sprite(i, 2, int(t*8), False, suits[i])
        canvas.blit(img, img.get_rect(center=(x-173, 459)))
        label(f'{tag}  {NAMES[suits[i]]}  /  {state}', 12, colors[i], x+18, 459)
    canvas.fill('#15253b', (0, 490, 960, 50))
    label('MOVE TO BROWSE     ACTION TO CONFIRM     FIRE RIGHT TO UNDO OR GO BACK',
          12, (202, 225, 242), 480, 515)
