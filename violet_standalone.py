#!/usr/bin/env python3
# Run from the root of your android_device_xiaomi_violet clone (branch lineage-23.2).
#
# Merges the leftover "common + device" duplicate sections of BoardConfig.mk and
# device.mk into single sections, the way an official standalone LineageOS tree
# has them (every "# Section" exactly once). Nothing is added, removed or changed
# in value; blocks only move. Re-running it is a no-op.
import os, re, sys

need = ['BoardConfig.mk', 'device.mk', 'extract-files.py']
if not all(os.path.exists(p) for p in need):
    sys.exit('Run this inside your violet device tree clone.')


def read(p):
    return open(p, encoding='utf-8').read()


def write(p, s):
    open(p, 'w', encoding='utf-8').write(s)


HEADER = re.compile(r'^# (\S.*)$')


def split_sections(text):
    """-> list of [title|None, body_lines]. A header is a '# Title' line that
    follows a blank line and is followed by a non-comment, non-blank line."""
    lines = text.rstrip('\n').split('\n')
    sections, cur = [], [None, []]
    sections.append(cur)
    for i, line in enumerate(lines):
        m = HEADER.match(line)
        prev_blank = i > 0 and lines[i - 1].strip() == ''
        nxt = lines[i + 1] if i + 1 < len(lines) else ''
        if m and prev_blank and nxt.strip() and not nxt.startswith('#'):
            cur = [m.group(1), []]
            sections.append(cur)
        else:
            cur[1].append(line)
    for s in sections:  # trim blank edges, keep inner blank lines
        while s[1] and not s[1][-1].strip():
            s[1].pop()
        while s[1] and not s[1][0].strip():
            s[1].pop(0)
    return sections


def join_sections(sections):
    out = []
    for title, body in sections:
        chunk = ([f'# {title}'] if title is not None else []) + body
        out.append('\n'.join(chunk))
    return '\n\n'.join(out) + '\n'


def key(t):
    return t.casefold()


def merge_file(path, marker, region_start):
    """marker: casefolded title of the last "main" section; everything after it
    is the leftover device block. region_start: first title of the alphabetical
    part of the file."""
    secs = split_sections(read(path))
    titles = [key(s[0]) if s[0] else None for s in secs]
    if marker not in titles:
        print(f'{path}: marker section not found, already merged?')
        return False
    m = titles.index(marker)
    main, tail = secs[:m + 1], secs[m + 1:]
    if not tail:
        print(f'{path}: nothing to merge')
        return False

    for t_title, t_body in tail:
        mt = [i for i, s in enumerate(main) if s[0] and key(s[0]) == key(t_title)]
        if mt:  # same section already exists -> append to the first one
            main[mt[0]][1] += [''] + t_body
            print(f'{path}: merged  "{t_title}" into "{main[mt[0]][0]}"')
            continue
        start = next(i for i, s in enumerate(main) if s[0] and key(s[0]) == region_start)
        pos = start
        for i in range(start, len(main) - 1):  # skip the marker section itself
            if main[i][0] and key(main[i][0]) <= key(t_title):
                pos = i
        main.insert(pos + 1, [t_title, t_body])
        print(f'{path}: placed  "{t_title}" after "{main[pos][0]}"')
    write(path, join_sections(main))
    return True


merge_file('BoardConfig.mk', 'wifi', 'audio')
merge_file('device.mk', 'api level, the device has been commercially launched on', 'audio')

# extract-files.py: PEP8 blank lines before the first def (cosmetic)
s = read('extract-files.py')
old = "]\n\ndef lib_fixup_vendor_suffix"
if s.count(old) == 1:
    write('extract-files.py', s.replace(old, "]\n\n\ndef lib_fixup_vendor_suffix"))
    print('extract-files.py: fixed blank lines before def')
print('done')
