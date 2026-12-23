"""Tiny LilyPond reader: just enough to turn a public-domain SATB carol engraving into note lists."""
import re

PC = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11)
NOTE = re.compile(r"^([a-g])(isis|eses|is|es|s)?([',]*)(\d+)?(\.*)(?:\*(\d+)(?:/(\d+))?)?(.*)$")


def _strip(body):
    body = re.sub(r'%[^\n]*', '', body)
    body = re.sub(r'"[^"]*"', '', body)
    body = re.sub(r'\\tempo[^\n]*', '', body)
    body = re.sub(r'\\override[^\n]*', '', body)
    body = re.sub(r'\\set[^\n]*', '', body)
    body = re.sub(r"\\relative\s+[a-g](?:is|es)?[',]*", '', body)
    body = re.sub(r'\\markup\s*\{[^}]*\}', '', body)
    body = re.sub(r'\\partial\s+\S+', '', body)
    body = re.sub(r'\\bar\b', '', body)
    body = re.sub(r'\\times?\s*\d+/\d+', '', body)
    body = re.sub(r'\\key\s+\S+\s+\\\w+', '', body)
    body = re.sub(r'\\time\s+\S+', '', body)
    body = re.sub(r'\\(?!rest)[A-Za-z]+', ' ', body)
    return body


def find_block(src, name):
    m = re.search(r'\b' + name + r"\s*=\s*\\relative\s+([a-g])(is|es)?([',]*)\s*\{", src)
    if not m:
        return None, None
    i = m.end()
    depth = 1
    while depth:
        depth += {'{': 1, '}': -1}.get(src[i], 0)
        i += 1
    ref = 48 + PC[m[1]] + {'is': 1, 'es': -1, None: 0}[m[2]] + 12 * (m[3].count("'") - m[3].count(','))
    return src[m.end():i - 1], ref


def parse(src, name):
    """-> [(beat, dur, midi)], tied notes joined. Beat unit = crotchet. Chords keep every tone."""
    body, ref = find_block(src, name)
    if body is None:
        return []
    body = _strip(body)
    body = re.sub(r'([\[\]()~|{}])', r' \1 ', body).replace('<', ' < ').replace('>', ' > ')
    t, dur, out, tie = 0.0, 1.0, [], False
    prev = ref          # diatonic reference
    in_chord, chord, first = False, [], None
    for tok in body.split():
        if tok == '~':
            tie = True
            continue
        if tok == '<':
            in_chord, chord = True, []
            continue
        if tok == '>':
            continue
        if in_chord and re.match(r'^\d', tok):
            m = re.match(r'(\d+)(\.*)', tok)
            dur = 4 / int(m[1]) * (2 - .5 ** len(m[2]))
            for p in chord:
                out.append([t, dur, p])
            prev = chord[0]
            in_chord = False
            t += dur
            continue
        if re.match(r'^[rsR]\d*\.*(\*\d+)?$', tok):
            m = re.match(r'^[rsR](\d+)?(\.*)(?:\*(\d+))?', tok)
            if m[1]:
                dur = 4 / int(m[1]) * (2 - .5 ** len(m[2]))
            t += dur * int(m[3] or 1)
            continue
        m = NOTE.match(tok)
        if not m or (m[8] and not m[8].startswith(('\\', '-', '^', '_', '!', '?'))):
            continue
        acc = {'is': 1, 'es': -1, 's': -1, 'isis': 2, 'eses': -2, None: 0}[m[2]]
        if m[4]:
            dur = 4 / int(m[4]) * (2 - .5 ** len(m[5]))
        # nearest by staff position
        step = 'cdefgab'.index(m[1])
        pr = prev
        po, ps = divmod(pr[1], 7) if isinstance(pr, tuple) else (None, None)
        if po is None:
            pc = pr % 12
            ps = min(range(7), key=lambda s: abs(PC['cdefgab'[s]] - pc))
            po = pr // 12
        d = step - ps
        o = po + (1 if d < -3 else -1 if d > 3 else 0) + m[3].count("'") - m[3].count(',')
        midi = o * 12 + PC[m[1]] + acc
        prev = (midi, o * 7 + step)
        if '\\rest' in (m[8] or ''):
            t += dur
            continue
        if in_chord:
            chord.append(midi)
            continue
        if tie and out and out[-1][2] == midi:
            out[-1][1] += dur
        else:
            out.append([t, dur, midi])
        tie = False
        t += dur
    return [tuple(x) for x in out]
