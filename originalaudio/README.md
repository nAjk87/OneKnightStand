# Musikoriginal och konverteringar

Här ligger kompositörernas trackerfiler och de oförändrade text­exporterna från Dn-FamiTracker. PAL- och NTSC-spåren som spelet spelar finns i [`audio/title-pastel-puf.txt`](../audio/title-pastel-puf.txt).

| Spår | Trackeroriginal | Text­export |
| --- | --- | --- |
| Knightfall Title | `Last Knight Standing Title.dnm` | `knightfall-title-original.txt` |
| Pastel Grey Palace | `Pastel Grey Palace.ftm` | `pastel-grey-palace-original.txt` |
| Vals | `vals.dnm` | `vals-original.txt` |

## Återskapa den nuvarande PUF-importen

Kör från repo­roten med Python 3. Sökvägarna nedan lämnar den aktiva musikfilen i fred. Sista kommandot kontrollerar att resultatet är identiskt.

```sh
music_work_dir="$(mktemp -d)"
git show ffb9929:audio/title-pastel-puf.txt > "$music_work_dir/base.txt"
python3 originalaudio/adapt-vals-pal.py "$music_work_dir/base.txt" "$music_work_dir/vals-pal.txt"
python3 originalaudio/adapt-vals-ntsc.py "$music_work_dir/vals-pal.txt" "$music_work_dir/vals-both.txt"
python3 originalaudio/adapt-pastel-ntsc.py "$music_work_dir/vals-both.txt" "$music_work_dir/combined.txt"
cmp "$music_work_dir/combined.txt" audio/title-pastel-puf.txt
```

Basfilen i Git innehåller de tidigare PUF-anpassningarna av titelspåret och Pastel Grey Palace för PAL. Skripten här återskapar tilläggen från trackerexporterna. De förutsätter arrangemanget i de här versionerna och kan behöva justeras när en ny låtversion kommer.
