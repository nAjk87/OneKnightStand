from pathlib import Path
import sys
from collections import defaultdict
import re, math
if len(sys.argv) != 3:
    raise SystemExit(f'Usage: {Path(sys.argv[0]).name} INPUT_PUF.txt OUTPUT_PUF.txt')
input_music, output = map(Path, sys.argv[1:])
archive = Path(__file__).resolve().parent
music=input_music.read_text()
source=(archive / 'pastel-grey-palace-original.txt').read_text()

def parse_track(track):
    header=track.splitlines()[0].split()
    length,speed=map(int,header[1:3])
    orders=[]
    patterns={}
    for line in track.splitlines():
        if line.startswith('ORDER '):
            orders.append([int(p,16) for p in line.split(':')[1].split()])
        if line.startswith('PATTERN '):
            pattern=int(line.split()[1],16)
            patterns[pattern]=[]
        if line.startswith('ROW '):
            patterns[pattern].append([s.split() for s in line.split(' : ')[1:]])
    rows=[]
    for order in orders:
        for index in range(length):
            row=[patterns[order[ch]][index][ch] for ch in range(5)]
            rows.append(row)
            if any('D00' in cell[3:] for cell in row):
                break
    return speed,rows

def macros(text):
    return {tuple(map(int,l.split(':')[0].split()[1:3])):tuple(map(int,l.split(':')[1].split()))
            for l in text.splitlines() if l.startswith('MACRO ')}

def instruments(text):
    return {int(f[1]): tuple(map(int,f[2:7])) for l in text.splitlines()
            if l.startswith('INST2A03 ') for f in [l.split()]}

used=defaultdict(dict)
for track in re.split(r'(?m)(?=^TRACK )',music)[1:]:
    speed, rows=parse_track(track)
    events=[[(i,c[ch]) for i,c in enumerate(rows) if c[ch][0]!='...'] for ch in range(4)]
    for ch, channel in enumerate(events):
        for (i,(note,inst,*_)),(j,_) in zip(channel,channel[1:]+[(len(rows)+channel[0][0],None)] if channel else []):
            if note not in ('---','===') and inst!='..':
                durations=used[int(inst,16)]
                durations[ch] = max(durations.get(ch,0), (j-i)*speed)
existing_macros=macros(music)
existing_inst=instruments(music)
defaults=((15,),(0,),(0,),(0,),(0,))

def envelopes(i):
    return tuple(existing_macros[k,n] if n>=0 else defaults[k] for k,n in enumerate(existing_inst[i]))
def extend(k, curve, n):
    return curve[:n] + ((0 if k==2 else curve[-1]),)*max(0,n-len(curve))
def profile(env,n):
    return tuple(extend(k,v,n) for k,v in enumerate(env))


def audible(env,ch,n):
    vol, arp, pitch, _, duty = profile(env,n)
    if ch == 2:
        return tuple(v != 0 for v in vol), arp, pitch
    if ch == 3:
        return vol, arp, tuple(v & 2 for v in duty)
    return vol, arp, pitch, duty

redirect={}
pool=[]
for i in sorted(used,key=lambda i:(-max(used[i].values()),i)):
    fits=next((other for other in pool if all(
        audible(envelopes(i),ch,256)==audible(envelopes(other),ch,256)
        for ch in used[i])),None)
    if fits is None: pool.append(i)
    else: redirect[i]=fits
print('Melodic used',len(used),'pool',len(pool),'potential aliases',len(redirect),redirect)
speed, rows = parse_track(source[source.index('TRACK '):])
assert speed == 6 and len(rows) == 12*64
source_macros=macros(source)
source_inst=instruments(source)
phase=0
vibrato=False
duty=[0]*5
current_inst=[None]*5
vibrato_notes=[]
for r,row in enumerate(rows):
    for ch,(note,inst,volume,*effects) in enumerate(row):
        assert volume=='.'
        for fx in effects:
            if fx=='V06':
                duty[ch]=2
            elif fx=='493':
                assert ch==1
                vibrato=True
            else:
                assert fx=='...', fx
        if inst!='..' and note not in ('---','==='): current_inst[ch]=int(inst,16)
        if ch==1 and note not in ('...','---','===') and vibrato:
            length=next((k-r for k in range(r+1,len(rows)) if rows[k][ch][0] != '...'),len(rows)-r)
            vibrato_notes.append((phase,duty[ch],length))
    if vibrato:
        phase=(phase+54)&63
print('Vibrato initial phases', len({(p,d) for p,d,n in vibrato_notes}), 'max length',max(n for p,d,n in vibrato_notes))

# Approximate only the starting phase of 493. Use its original rate and
# depth table for the actual sweep, with eight starting phases to fit PUF.
depth_table=[int(math.sin(j*3.1415/32)*4) for j in range(16)]
def pitch_at(phase):
    quadrant, step=divmod(phase&63,16)
    return depth_table[step if quadrant%2==0 else 15-step] * (1 if quadrant<2 else -1)

def pitch_curve(phase):
    offsets=[pitch_at(phase+9*(i+1)) for i in range(1+64)]
    return (offsets[0],*(b-a for a,b in zip(offsets,offsets[1:])))

new_instruments={}
assignments=[]
patterns=[]
phase=0
vibrato=False
duty=[0]*5
current_inst=[None]*5
for r,row in enumerate(rows):
    cells=[]
    for ch,(note,inst,volume,*effects) in enumerate(row):
        for fx in effects:
            if fx=='V06':
                duty[ch]=2
            elif fx=='493':
                vibrato=True
        if note in ('...','---','==='):
            cells.append(('---' if note=='===' else note,None))
            continue
        if inst!='..':
            current_inst[ch]=int(inst,16)
        refs=source_inst[current_inst[ch]]
        assert all(ref==-1 for ref in refs[1:])
        vol=source_macros[0,refs[0]]
        pitch=(0,)
        if ch==1 and vibrato:
            phase_bin=((phase+4)//8*8)&63
            pitch=pitch_curve(phase_bin)
        env=(vol,(0,),pitch,(0,),(duty[ch],))
        key=(env,1 if pitch!=(0,) else -1)
        if key not in new_instruments:
            new_instruments[key]=set()
        new_instruments[key].add(ch)
        cells.append((note,key))
    patterns.append(cells)
    if vibrato:
        phase=(phase+54)&63

# Prefer existing instruments with equivalent envelopes when available.
mapped={}
fresh=[]
for key, chans in new_instruments.items():
    env,loop=key
    reusable=next((i for i in existing_inst if i!=246
                   and all(audible(env,ch,256)==audible(envelopes(i),ch,256) for ch in chans)),None) if loop==-1 else None
    if reusable is None:
        fresh.append(key)
    else:
        mapped[key]=reusable
print('New profiles',len(new_instruments),'reuse',list(mapped.values()),'fresh',len(fresh))
# Each note uses a byte index, and the silent instrument uses one slot.
required=max(0,len(used)+len(fresh)-255)
aliases=dict(list((i,j) for i,j in redirect.items() if i not in mapped.values())[:required])
assert len(aliases)==required
print('Equivalent instrument aliases:',aliases)
for i,j in aliases.items():
    assert all(audible(envelopes(i),ch,256)==audible(envelopes(j),ch,256) for ch in used[i])

music_lines=[]
for line in music.splitlines():
    if line.startswith('INST2A03 ') and int(line.split()[1]) in aliases:
        continue
    if line.startswith('ROW '):
        def remap(m):
            old=int(m[2],16)
            return m[1]+f'{aliases.get(old,old):02X}'
        line=re.sub(r'(:\s+\S+\s+)([0-9A-F]{2})(?=\s)',remap,line)
    music_lines.append(line)
combined='\n'.join(music_lines).rstrip()+'\n'
free=iter(sorted(aliases)+list(range(255,255+len(fresh))))
added_macros=[]
added_inst=[]
for key in fresh:
    i=next(free)
    assert i<256
    mapped[key]=i
    env,loop=key
    refs=[]
    for k,curve in enumerate(env):
        if curve==defaults[k]:
            refs.append(-1)
            continue
        macro_loop=loop if k==2 else -1
        identifier=next((n for (kind,n),v in existing_macros.items() if kind==k and v==curve),None) if macro_loop==-1 else None
        if identifier is None:
            identifier=max((n for kind,n in existing_macros if kind==k),default=-1)+1
            added_macros.append(f'MACRO {k} {identifier} {macro_loop} -1 0 : '+' '.join(map(str,curve)))
            existing_macros[k,identifier]=curve
        refs.append(identifier)
    added_inst.append(f'INST2A03 {i} '+' '.join(map(str,refs))+' "Pastel NTSC"')

def insert(text,before,lines):
    i=text.index(before)
    return text[:i]+'\n'.join(lines)+'\n\n'+text[i:]
combined=insert(combined,'DPCMDEF 0 ',added_macros)
combined=insert(combined,'KEYDPCM 246 ',added_inst)
track=['TRACK 64 6 150 "pastel_grey_palace_ntsc"','COLUMNS : 1 1 1 1 1','']
for i in range(12):
    track.append(f'ORDER {i:02X} : '+' '.join([f'{i:02X}']*5))
for p in range(12):
    track.extend(['',f'PATTERN {p:02X}'])
    for r in range(64):
        cells=[f'{note} {mapped[key]:02X} . ...' if key is not None else f'{note} .. . ...' for note,key in patterns[p*64+r]]
        track.append(f'ROW {r:02X} : '+' : '.join(cells))
combined=combined+'\n'+'\n'.join(track)+'\n'

actual=parse_track('\n'.join(track))[1]
assert len(actual)==len(rows)
for orig,dest in zip(rows,actual):
    assert [(n if n!='===' else '---') for n,*_ in orig]==[n for n,*_ in dest]
assert len(set(used)-aliases.keys()) + len(fresh) <= 255
assert [l for l in combined.splitlines() if l.startswith(('DPCM','KEYDPCM'))]==[l for l in music.splitlines() if l.startswith(('DPCM','KEYDPCM'))]
output.write_text(combined)

print('Verified unchanged note grid, 768 rows and no added DPCM.')
