from collections import Counter
from pathlib import Path
import sys
import math
import re

if len(sys.argv) != 3:
    raise SystemExit(f'Usage: {Path(sys.argv[0]).name} INPUT_PUF.txt OUTPUT_PUF.txt')
input_music, output = map(Path, sys.argv[1:])
archive = Path(__file__).resolve().parent
original = (archive / 'vals-original.txt').read_text()
music = input_music.read_text()
assert re.search(r'^TRACK\s+48\s+5\s+115\s+"New song"$', original, re.M)

def read_macros(text, kind):
    result = {}
    for line in text.splitlines():
        if line.startswith(kind + ' '):
            fields, values = line.split(':')
            macro, index, loop, release, mode = map(int, fields.split()[1:])
            result[macro, index] = (loop, release, mode, list(map(int, values.split())))
    return result

source_macros = read_macros(original, 'MACRO')
vrc6_macros = read_macros(original, 'MACROVRC6')
existing_macros = read_macros(music, 'MACRO')
macro_lines = []
inst_lines = []
inst_map = {}

def add_macro(kind, values):
    index = max((i for k, i in existing_macros if k == kind), default=-1) + 1
    existing_macros[kind, index] = (-1, -1, 0, values)
    macro_lines.append(f'MACRO {kind} {index} -1 -1 0 : ' + ' '.join(map(str, values)))
    return index

def add_instrument(source, name, vol, arp=None, pitch=None, duty=None):
    index = max(map(int, re.findall(r'^INST2A03\s+(\d+)', music, re.M))) + len(inst_lines) + 1
    assert index < 255
    refs = [add_macro(k, v) if v is not None else -1 for k, v in enumerate([vol, arp, pitch, None, duty])]
    inst_lines.append(f'INST2A03 {index} ' + ' '.join(map(str, refs)) + f' "{name}"')
    inst_map[source] = index

# The source updates instrument macros at 60 Hz. The lobby runs at 55.2 Hz.
# Sample the original curves at the closest elapsed time to each lobby tick.
def source_tick(frame):
    return (frame * 25 + 11) // 23

def resample(values):
    return [values[min(source_tick(f), len(values) - 1)] for f in range(math.ceil(len(values) * 23 / 25))]

_, _, mode, volume = source_macros[0, 8]
assert mode == 0
add_instrument(0x15, 'Vals pulse', resample(volume), duty=resample(source_macros[4, 5][3]))

_, sustain, mode, volume = vrc6_macros[0, 1]
assert sustain == 7 and mode == 0
loop, _, mode, pitch = vrc6_macros[2, 0]
assert loop == 0 and mode == 0 and sum(pitch) == 0
pitch_periods = [sum(pitch[:i + 1]) for i in range(len(pitch))]
# 23 lobby ticks equal 25 source ticks. Twelve repetitions also return
# the source vibrato to its initial phase. No note sustains that long.
vibrato_frames = 120
absolute_pitch = [pitch_periods[source_tick(f) % len(pitch)] for f in range(vibrato_frames)]
pitch_delta = [absolute_pitch[0], *(b - a for a, b in zip(absolute_pitch, absolute_pitch[1:]))]
add_instrument(0x02, 'Vals vibrato', resample(volume[:sustain + 1]), pitch=pitch_delta)

for inst, name, vol_id, arp_id in ((0x09, 'Vals closed noise', 0, 0), (0x0A, 'Vals open noise', 1, 1)):
    _, _, _, volume = source_macros[0, vol_id]
    loop, _, mode, arp = source_macros[1, arp_id]
    assert mode == 1
    # The source uses absolute noise pitches and every row note is 4-#.
    # Convert to PUF offsets and expand the loop through the audible tail.
    length = max(len(volume), len(arp))
    curve = [arp[f if f < len(arp) else loop + (f - loop) % (len(arp) - loop)] - 4 for f in range(length)]
    add_instrument(inst, name, resample(volume), arp=resample(curve))

rows = {}
order = []
pattern = None
for line in original.splitlines():
    if line.startswith('ORDER '):
        slots = [int(i, 16) for i in line.split(':')[1].split()]
        assert len(set(slots)) == 1
        order.append(slots[0])
    elif line.startswith('PATTERN '):
        pattern = int(line.split()[1], 16)
        rows[pattern] = []
    elif line.startswith('ROW '):
        row, *channels = line.split(' : ')
        assert len(channels) == 5 and int(row.split()[1], 16) == len(rows[pattern])
        fields = [cell.split() for cell in channels]
        assert all(vol == '.' and fx == '...' for _, _, vol, fx in fields)
        assert fields[4] == ['...', '..', '.', '...']
        rows[pattern].append(fields)

assert len(order) == 8 and all(len(rows[p]) == 48 for p in order)
last_instrument = [None] * 5
last_note_row = [None] * 5
max_vibrato_hold = 0
rendered = {}
note_counts = Counter()
for page, pattern in enumerate(order):
    rendered[pattern] = []
    for row, fields in enumerate(rows[pattern]):
        cells = []
        for ch, (note, inst, vol, fx) in enumerate(fields):
            if note != '...':
                i = page * 48 + row
                if last_instrument[ch] == 2 and last_note_row[ch] is not None:
                    max_vibrato_hold = max(max_vibrato_hold, (i - last_note_row[ch]) * 6)
                last_note_row[ch] = None
                if note != '---':
                    note_counts[ch] += 1
                    if inst != '..':
                        last_instrument[ch] = int(inst, 16)
                    assert last_instrument[ch] in inst_map
                    inst = f'{inst_map[last_instrument[ch]]:02X}'
                    last_note_row[ch] = i
            else:
                assert inst == '..'
            cells.append(' '.join((note, inst, vol, fx)))
        rendered[pattern].append(f'ROW {row:02X} : ' + ' : '.join(cells))
for ch, row in enumerate(last_note_row):
    if last_instrument[ch] == 2 and row is not None:
        max_vibrato_hold = max(max_vibrato_hold, (384 - row) * 6)
assert max_vibrato_hold <= vibrato_frames, max_vibrato_hold

track = ['TRACK 48 6 150 "lobby_vals"', 'COLUMNS : 1 1 1 1 1', '']
track.extend(f'ORDER {page:02X} : ' + ' '.join([f'{pattern:02X}'] * 5) for page, pattern in enumerate(order))
for pattern, lines in sorted(rendered.items()):
    track.extend(['', f'PATTERN {pattern:02X}', *lines])

def insert_before(text, marker, inserted):
    at = text.index(marker)
    return text[:at] + inserted + '\n\n' + text[at:]

music = insert_before(music, 'INST2A03 0 ', '\n'.join(macro_lines))
# Keep the sample definitions in their existing section.
macro_block = '\n'.join(macro_lines) + '\n\n'
music = music.replace(macro_block, '')
music = insert_before(music, 'DPCMDEF 0 ', '\n'.join(macro_lines))
music = insert_before(music, 'KEYDPCM 246 ', '\n'.join(inst_lines))
music = music.rstrip() + '\n\n' + '\n'.join(track) + '\n'

output.write_text(music)
print(f'Notes per channel: {dict(note_counts)}; {len(order) * 48} rows; longest vibrato: {max_vibrato_hold} ticks')
