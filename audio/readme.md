# Sound effects

`kill.ftm` is the editable FamiTracker source for all four effects. The filename
is retained to keep the existing PUF import paths. FamiTracker module format
0.4.40, 2A03 only, PAL, speed 1, tempo 125; no DPCM or expansion audio.

## Tracks

- `kill` (track 0): accepted noise-only body hit, unchanged. Noise pitches
  9, 8, A, 7, 6, 4, 2; volumes F, C, 9, 6, 4, 2, 1. Cut/C00 on row 07,
  approximately 140 ms. Pulse channels and triangle are empty.
- `clash` (track 1): Steel Clash from the supplied `Steel_Clash_Pulse_Only.ftm`.
  Pulse 1 plays D5 with a 12,9,7,6,5,4,3,2,1,1,0 envelope; pulse 2
  plays G#5 with a quieter 4,3,2,2,1,1,0 overtone. This slightly extends the
  softened variant and lowers both tones another semitone. No noise, triangle or DPCM. Notes cut on row 0B;
  C00 is added there so the PUF SFX import terminates. The original speed-1
  NTSC/150 timing is adapted to speed-1 PAL/125; the existing 6/5 audio cadence
  brings playback to approximately the source's 60 ticks/s. Source instruments
  are remapped after the unchanged kill instrument. `steel-clash-original.ftm`
  preserves the supplied module unchanged.

The user supplied royalty-free MP3 references:
`dragon-studio-violent-sword-slice-2-393841.mp3` for the body hit and
`dragon-studio-sword-clashhit-393837.mp3` for clash. These are synthesized
NES interpretations, not playback of either MP3 sample. Reference signal
analysis guided transient length and frequency balance; timbre still needs
to be auditioned in-game. Both effects start on row 00, without leading silence.

`kill.txt` and `kill.nsf` contain all four tracks and must be exported together
after edits. The local Dn-FamiTracker CLI was used to verify these exports:
https://dn-programming-core-management.github.io/Dn-help/hlp/command_line.htm

The game currently imports music from `music.txt` and all four SFX from
`kill.txt`/`kill.nsf`. PUF is initialized for PAL; APU channels pulse 2
and noise are enabled. `start_player_death` triggers `puf_sfx_kill`.
`check_katanas` triggers `puf_sfx_clash` once per frame with a confirmed sword
clash, rather than once per clashing player. Wall contacts remain silent.
PUF processing runs at the end of NMI, after PPU/OAM/palette/scroll
operations. A PAL tempo experiment now runs one extra audio tick every fifth
hardware frame: six updates per five PAL frames, approximately 60 ticks/s.
This raises both music and SFX speed by 20%; their durations become 5/6 of
the previous values. BattleTheme remains at speed 5; the alternate Track 19 arrangement remains at speed 6. One NMI in
five now does two audio updates. Each match randomly selects one of five songs: BattleTheme, Unbreakable Determination, Skull Man, Smurfs One Instrument, or Gremlins Office. BattleTheme loops directly; Unbreakable Determination plays its intro once before looping its main track. Actual output latency still
depends on emulator/audio settings and should be tested in-game.

## Track 19 arrangement

Source track 19 is **Unbreakable Determination** from the supplied Ninja Gaiden
arrangement by MiniMacro Sound. Original composer and arranger metadata are
preserved in both tracker files; this music is not an original game composition.

- `track19-original.dnm`: that one source track extracted with original VRC6
  channels, groove, effects, tuning and metadata. Its exported rows were checked
  against the supplied source. The user's original Downloads file is untouched.
- `track19-puf.ftm`: editable, reduced 2A03 test arrangement for this game.
- `track19-puf.txt`: Dn-FamiTracker export used by NESfab's music importer.
  Re-export this file after editing the reduced FTM. Music does not need an NSF.
- `conversion-report.json`: exact counts and timing differences in the reduction.

The ordinary pulse 1, pulse 2, triangle and noise parts are retained. VRC6
channels are omitted. Volume-column and Vxx duty commands are baked into
instrument variants; 37 mid-note changes re-articulate the current note to
apply a new instrument. Vibrato commands, fine detuning, M54 and the module's
-18-cent global tuning are omitted. Finite drum pitch envelopes are expanded
from the original short loops. No unsupported pattern effect or volume column
remains in the converted export.

The original groove is 4,3,3,3 NTSC frames per row. The reduction now uses
constant speed 6 at PAL with half as many pattern rows. Its tempo matches the
initial speed 3 conversion (about 11% slower than the source), while avoiding
PUF's expensive sub-speed-4 update mode. Existing instrument envelopes keep
their original frame lengths. No additional note was discarded during retiming.

One E3/F#3 pair in main pattern 04 used consecutive old rows (38/39 hex).
A dedicated instrument holds E3 for three PAL frames, then changes arpeggio
to +2 semitones for F#3 and restarts the original volume envelope at that point.
This preserves both pitches and their timing using only supported instrument
macros; no unsupported delayed-note or speed-change command is introduced.
The converted intro has 16 rows and the main loop has 13 patterns of 32 rows.

The source has a 32-row intro and a loop starting at its second order. PUF
tracks split these into `unbreakable_determination_intro` and
`unbreakable_determination`. The game handles the intro-to-loop transition when this song is selected. Returning to the title stops whichever music is selected.
Kill/clash effects keep their existing triggers and temporarily use their
channels over the music. Actual balance, transitions, and CPU cost require a
build and in-game test. No game build was run for this change.

## BattleTheme

`battle-puf.ftm` and `battle-puf.txt` are a separate PUF-compatible adaptation
of **Battle** by **Ted Kerr (2017)**. Source files in Downloads are untouched.
When selected at match start it plays with
`puf_track_battle_theme` and loops directly; returning to the title stops it. `battle-conversion-report.json` records the adaptation.

Speed 5 and tempo 150 are retained. With the current 6/5 PAL audio-tick hack,
the tempo is approximately the original NTSC tempo: 320 audible rows,
1600 audio ticks, about 26.7 seconds per full pass. All ordinary NES voices,
notes, note cuts, ordering and pattern durations are retained. The two Bxx
commands already jumped to the next order at row 1F, so they become D00.

Volume-column changes are baked into 24 instrument variants. Mid-note changes
re-articulate the same pitch with a continuation of its original volume/duty
envelopes; this may affect oscillator phase but preserves the envelope timing.
A script compared all 1600 ticks against the source: note pitches and volume
envelopes match. No unsupported pattern commands or volume columns remain.

The 472 vibrato is approximated with a finite, loopless pitch-delta envelope:
speed 7, shallow +/-2 timer steps, note-relative phase. This is a musical
approximation, not exact emulation of FamiTracker's vibrato table or phase.
Its longest active segment is shorter than the precomputed envelope. All
vibrato generation happens offline; no runtime sine calculation is added.
The module was opened/exported by Dn-FamiTracker; NESfab compilation and
in-game listening remain untested. No game build was run for this change.

## Combined music import

`music.txt` contains ten PUF tracks for five match songs and Aquatic
Ambience on the initial loading/start screen, including separate intros where needed.
The game randomly selects one of the five match songs at each match start; repeats
are allowed. A separate timing-seeded RNG leaves bot and spawn RNG untouched.
Audio processing cadence and sound-effect triggers are unchanged.

Edit the individual `track19-puf.ftm` or `battle-puf.ftm` or any of the new `*-puf.ftm` files, export its matching
TXT, then run `python3 audio/merge-music.py` to regenerate `music.txt`. The
merger remaps instruments and macros into a shared namespace without changing
notes, timing or envelopes. Keep the individual exports as generator inputs.

## Skull Man

From the supplied `19 - Megaman 4 - Skullman.ftm`, in the Necrophageon
FamiTracker folder. Its original title/author/copyright fields were blank;
no inferred composer or rights metadata is added.

- `skull-original.ftm`: unchanged supplied file.
- `skull-puf.ftm` / `skull-puf.txt`: PUF-compatible arrangement and export.
- `skull-conversion-report.json`: conversion details and verification limits.

Speed 5 / tempo 150, all four ordinary voices and the eleven-order sequence
are retained. Pattern breaks retain the original shortened patterns; final
B00 becomes a D00 end, with PUF looping the whole track. One pass is 560 rows,
2800 audio ticks, approximately 46.7 seconds with the current PAL 6/5 cadence.

Gxx note delays, Sxx cuts, release tails, volume columns, Axx volume slides
and Vxx duty changes are baked into finite instrument curves offline. Pitch
slides/portamento and vibrato use approximate timer curves; the vibrato is
a sine approximation, not the exact tracker table. This is a test arrangement,
not a claim of bit-exact tracker playback. No runtime effect interpreter or
additional audio processing ticks are introduced.

The generated FTM was opened/exported with Dn-FamiTracker; its patterns,
instruments and macros survived that roundtrip. A separate curve check
verified 11,200 channel ticks against the offline conversion model. That
check does not prove equivalence to the original tracker audio. In-game
listening and NESfab compilation remain to be done; no game build was run.

## Smurfs, Gremlins and title music

The two additional match songs are `smurfs` and `gremlins_office`. Their adapted `*-puf.ftm` and `*-puf.txt` files are
editable test arrangements. `*-original.ftm` preserves each supplied file
byte for byte. Embedded source credits are retained; full metadata and
conversion limits are recorded in each `*-conversion-report.json`.

`aquatic_ambience` plays only on the initial loading/start screen. Pressing
Start stops it when entering the lobby. The lobby has no music, including after
a match; gameplay sound effects can still play. Aquatic is excluded from match randomization.
Aquatic, Smurfs One Instrument, and Gremlins preserve their original intro
and Bxx loop boundaries via separate PUF tracks. The generic intro handler
now selects the appropriate main loop instead of always selecting Ninja Gaiden.

No new runtime audio ticks or effect interpreter were added. Existing PAL
6/5 cadence remains. Smurfs One Instrument uses speed 7
with the original alternating 3/4-tick timing baked into curves. Gremlins
uses speed 6. Fine pitch modulation is reduced to semitone movement in these
two arrangements; releases, cuts, duty and volume effects use finite curves.
Both Gremlins and Aquatic use ordinary NES DPCM samples, not expansion audio.
Their nine samples (including key pitch/loop assignments) are retained.
APU/DPCM integration and ROM placement still require the user's game build.

Aquatic is a deliberately reduced arrangement to fit the shared PUF instrument
table. It uses speed 4, nearest-row note timing, three nonzero volume levels
sampled at note onset, and standardized release tails. Sixty same-row note
collisions retain only the later note. Fine pattern pitch slides, vibrato,
mid-note volume automation and pattern duty overrides are omitted; original
instrument arpeggios, short pitch envelopes and duty envelopes remain. DPCM
onsets in this file remain exactly aligned. The complete pass still uses
6688 audio ticks; its intro is 2464 ticks, and its loop starts at source order 7.
This version especially needs listening; it is not an exact reconstruction.

The combined PUF text has 229 instrument definitions. The merger now remaps
DPCM sample IDs and key assignments as well as instruments/macros. It pads
blank patterns and rows omitted by tracker export, because PUF consumes
rows in file order. Do not remove that padding step. The adapted FTM files
were opened/exported by Dn-FamiTracker, with checks of notes, timing, macros,
instruments, sample bytes and sample key assignments. No game build was run.

Smurfs Swamps was removed from the match selection and combined import.
Its source and prepared files remain archived on disk.

Entering the silent lobby explicitly writes `$0F` to `$4015` after
`puf.stop(0)`. PUF stop resets its sequencer/instruments but does not stop
hardware DPCM playback; this write stops a looping sample left by Aquatic
or Gremlins. The ordinary four channels remain enabled for SFX.

## Subtle sword swing

`swing` is SFX track 2, triggered once when a playable attack starts, in any
direction and whether grounded or airborne, including in the lobby. Noise
only, normal mode V00, pitches 6,5,4,2,1 and volumes 3,7,7,4,3; cut/C00 on
row 05. Peak tracker volume is 7/15 versus kill's 15/15; perceived loudness
still needs auditioning. With the existing PAL cadence the five ticks last
about 83 ms. No pulse, triangle or DPCM is used.

Kill and clash set an eight-game-frame swing suppression timer so a new
quiet swing cannot replace a stronger impact on the shared noise channel.
Their existing tracks and triggers remain unchanged. TXT/NSF exports contain
all four tracks; Dn-FamiTracker export checks preserved existing effect rows.
No game build was run.

## Short jump takeoff

`jump` is SFX track 3: a normal-mode noise-only takeoff, pitches 3,2,1 and
volumes 6,3,1, then cut/C00 on row 03. At the current PAL cadence this is
approximately 50 ms, without a tonal arcade-style rising pitch. It triggers
on a successful ground jump or wall jump, including in the lobby, but not
when dropping through a platform or pressing jump in empty air. Jumps yield
to a swing already started that frame and to the existing recent-impact
suppression timer; multiple simultaneous jumps share one sound. Existing
kill/clash/swing tracker rows are unchanged. TXT/NSF exports were verified;
no game build was run.
