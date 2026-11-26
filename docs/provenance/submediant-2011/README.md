# Submediant’s Perl origins

Richard Lee’s 2011 blog documents writing software to give the Little Robots, including Seña, their voices. The project began with MPEG-4 Structured Audio, moved to a standalone Perl WAV generator, then grew into an engine with a text score format, instrument classes, envelopes, ties, chords and stereo. The 2014 ChucK post documents a distinct later experiment.

## Recovered source

- [October 2011 snapshot](../../../archive/submediant-perl/2011-10-10/), from [commit `d38ee24`](https://github.com/rl337/agenticness/tree/d38ee242711870a8221f323a81ad270e7d5fccdf/main/submediant), is the closest checked snapshot before the Sputnik post. The [stereo commit](https://github.com/rl337/agenticness/commit/f47be940c1c147c55733d5304d97db57b949bba7) and [naming commit](https://github.com/rl337/agenticness/commit/4cdd650b74f7a9e7b6e0404e1b29425df3bee45e) are in the same history, then known as `rl337/stashed`.
- [January 2012 snapshot](../../../archive/submediant-perl/2012-01-28/) and [the earlier MPEG-4 source](../../../archive/submediant-perl/mpeg4-structured-audio/) were extracted from [`6f773e4`](https://github.com/rl337/agenticness/tree/6f773e47d2a73ccc91ef62d0e20897c85f55cdc1/main). Their included files are byte-for-byte Git blobs. The January snapshot adds a static instrument and contains the later tests.
- [Blog-recovered files](../../../archive/submediant-perl/blog-recovered/) include the September 8 standalone WAV generator and original *Echoes of Sputnik* score. The standalone blog code’s nonbreaking spaces were converted to ordinary spaces so Perl can parse it. The October snapshot does not contain the Sputnik score itself; that came from the blog.
- The Git snapshots are selective exports of the original project, not complete repository copies. *Imagine*, *All Through the Night*, and *Minuet in G* are linked via the original posts and [old score directory](https://github.com/rl337/agenticness/tree/d38ee242711870a8221f323a81ad270e7d5fccdf/main/submediant/scores), rather than duplicating transcriptions or arrangements with third-party provenance.

## Render the Sputnik score

Run from the current repository root with a standard Perl installation:

```sh
mkdir -p build/historical-audio
legacy=archive/submediant-perl
perl -I "$legacy/2011-10-10/lib" "$legacy/2011-10-10/bin/submediant.pl" \
  build/historical-audio/echoes-of-sputnik.wav \
  "$legacy/2011-10-10/etc/aliases.txt" "$legacy/blog-recovered/echoes_of_sputnik.txt"
PERL5LIB="$legacy/2012-01-28/lib" prove "$legacy"/2012-01-28/t/Submediant/*.t
```

Verified: the October Perl engine produced an 11.5-second stereo 44.1 kHz PCM WAV, and the January tests passed (54 assertions). This is a reproducible new render, not the original blog MP3. The original player URLs are recorded in the corresponding posts, but no successful captures of those audio files were found. The historical MP3 shell wrapper is preserved but was not needed for WAV rendering or validated.

## Blog posts

- 2011-08-16: [Messing with Structured Audio](posts/2011-08-16-messing-with-structured-audio.md)
- 2011-08-18: [Structured Audio C Major Scale](posts/2011-08-18-structured-audio-c-major-scale.md)
- 2011-09-08: [Exit Structured Audio, Enter Home Grown](posts/2011-09-08-exit-structured-audio-enter-home-grown.md)
- 2011-09-13: [Submediant, the voice of robots](posts/2011-09-13-submediant-the-voice-of-robots.md)
- 2011-09-27: [Submediant: Imagine – A work in progress](posts/2011-09-27-submediant-imagine-a-work-in-progress.md)
- 2011-10-04: [Breaking out Instruments](posts/2011-10-04-submediant-breaking-out-instruments.md)
- 2011-10-11: [Submediant in Stereo and the Sounds of Sputnik](posts/2011-10-11-submediant-in-stereo-and-the-sounds-of-sputnik.md)
- 2014-02-23: [Building infrastructure in ChucK](posts/2014-02-23-building-infrastructure-in-chuck.md)
