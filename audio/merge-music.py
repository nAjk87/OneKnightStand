"""Regenerate music.txt after re-exporting a prepared *-puf.ftm.
Run: python3 audio/merge-music.py
Original/editable tracker files keep their individual metadata.
"""
from pathlib import Path
import re
root=Path(__file__).resolve().parent
sources=['track19-puf.txt','battle-puf.txt','skull-puf.txt','smurfs-puf.txt','gremlins_office-puf.txt','aquatic_ambience-puf.txt']
macros=[];instruments=[];samples=[];keys=[];tracks=[]
next_macro=[0]*5;next_instrument=0;next_sample=0;header=None
for filename in sources:
    text=(root/filename).read_text()
    if header is None:header=text[:text.index('# SEQUENCES block')]
    macro_map={};sample_map={};instrument_map={}
    for line in text.splitlines():
        if line.startswith('MACRO '):
            fields,values=line.split(':',1)
            kind,index,loop,release,setting=map(int,fields.split()[1:])
            assert loop==-1 and release==-1 and setting==0
            new=next_macro[kind];next_macro[kind]+=1;macro_map[kind,index]=new
            macros.append(f'MACRO {kind} {new} {loop} {release} {setting} :{values}')
        elif line.startswith('DPCMDEF '):
            match=re.fullmatch(r'DPCMDEF\s+(\d+)\s+(\d+)\s+(".*")',line)
            old,size,name=match.groups();sample_map[int(old)]=next_sample
            samples.append(f'DPCMDEF {next_sample} {size} {name}');next_sample+=1
        elif line.startswith('DPCM :'):samples.append(line)
    for line in text.splitlines():
        if line.startswith('INST2A03 '):
            fields,name=line.split('"',1);old,*refs=map(int,fields.split()[1:])
            instrument_map[old]=next_instrument
            refs=[macro_map[kind,ref] if ref>=0 else -1 for kind,ref in enumerate(refs)]
            instruments.append(f'INST2A03 {next_instrument} '+' '.join(map(str,refs))+' "'+name)
            next_instrument+=1
    for line in text.splitlines():
        if line.startswith('KEYDPCM '):
            fields=line.split();fields[1]=str(instrument_map[int(fields[1])]);fields[4]=str(sample_map[int(fields[4])]);keys.append(' '.join(fields))
    song=text[text.index('TRACK '):].split('# JSON block')[0].rstrip()
    def remap_row(match):
        prefix,index=match.groups()
        return prefix+f'{instrument_map[int(index,16)]:02X}'
    song='\n'.join(re.sub(r'(:\s+\S+\s+)([0-9A-F]{2})(?=\s)',remap_row,line) if line.startswith('ROW ') else line for line in song.splitlines())
    tracks.append(song)
# PUF uses byte instrument IDs. The combined text may exceed an editable FTM's
# 64-instrument limit; macro identifiers are offline map keys, not runtime IDs.
assert next_instrument<=255 and next_sample<=255
# Tracker text exports may omit blank patterns/rows. PUF consumes rows in file
# order, so explicitly pad every ordered pattern to its declared TRACK length.
combined='\n\n'.join(tracks)
def pad_track(match):
    block=match.group();lines=block.splitlines();length=int(lines[0].split()[1]);orders=[];patterns={};prefix=[];pattern=None
    for line in lines:
        if line.startswith('PATTERN '):pattern=int(line.split()[1],16);patterns.setdefault(pattern,{})
        elif line.startswith('ROW '):patterns[pattern][int(line.split(':')[0].split()[1],16)]=line
        elif pattern is None:
            prefix.append(line)
            if line.startswith('ORDER '):orders.extend(int(x,16) for x in line.split(':')[1].split())
    for pattern in sorted(set(orders)|set(patterns)):
        prefix.append(f'PATTERN {pattern:02X}')
        for row in range(length):prefix.append(patterns.get(pattern,{}).get(row,f'ROW {row:02X} : '+' : '.join(['... .. . ...']*5)))
    return '\n'.join(prefix)+'\n'
combined=re.sub(r'^TRACK .*?(?=^TRACK |\Z)',pad_track,combined,flags=re.M|re.S)
output=header+'# SEQUENCES block\n'+'\n'.join(macros)+'\n\n# DPCM SAMPLES block\n'+'\n'.join(samples)+'\n\n# INSTRUMENTS block\n'+'\n'.join(instruments+keys)+'\n\n'+combined
(root/'music.txt').write_text(output)
print(f'Merged {len(re.findall(r"^TRACK ",combined,re.M))} tracks, {next_instrument} instruments, {next_sample} DPCM samples; macro counts: {next_macro}')
