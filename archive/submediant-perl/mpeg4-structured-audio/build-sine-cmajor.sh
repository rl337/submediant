#!/bin/bash

INSTRUMENT=simple/sine
SCORE=scales/cmajor

SONGTITLE="Sine C Major Scale"
ALBUMNAME="Let Them Eat Test"
ARTIST="Little Robots"
YEAR="2011"
GENRE="other"

TEMPDIR=/tmp
FINALDIR=./

SAOL="instruments/$INSTRUMENT.saol"
SASL="scores/$SCORE.sasl"

INSTRUMENTNAME=`basename $INSTRUMENT`
SCORENAME=`basename $SCORE`

PIECENAME="$INSTRUMENTNAME-$SCORENAME"
WAVFILE="$TEMPDIR/$PIECENAME.wav"
MP4FILE="$TEMPDIR/$PIECENAME.mp4"
MP3FILE="$TEMPDIR/$PIECENAME.mp3"
CFILE="$TEMPDIR/$PIECENAME.c"
SOUNDEXE="$TEMPDIR/$PIECENAME.out"

SFRONTEXE=/opt/sfront/bin/sfront

if [ ! -d "$FINALDIR" ]; then
    echo "destination dir $FINALDIR doesn't exist." 1>&2
    exit -1
fi

if [ ! -x "$SFRONTEXE" ]; then
    echo "sfront executable '$SFRONTEXE' not found or not executable" 1>&2
    exit -1
fi

if [ ! -f "$SAOL" ]; then
    echo "Could not find instrument file: $SAOL" 1>&2
    exit -1
fi

if [ ! -f "$SASL" ]; then
    echo "Could not find instrument file: $SASL" 1>&2
    exit -1
fi

if [ ! -d "$TEMPDIR" ]; then
    echo "Could not find temp dir: $TEMPDIR" 1>&2
    exit -1
fi

REPLACEDSCORE="$TEMPDIR/$SCORENAME-processed.sasl"
cat "$SASL" | sed -e "s/@INSTRUMENT@/$INSTRUMENTNAME/g" > "$REPLACEDSCORE"

$SFRONTEXE -orc "$SAOL" -sco "$REPLACEDSCORE" -bitout "$MP4FILE" -aout "$WAVFILE" -o "$CFILE"
if [ $? -ne 0 ]; then
    echo "sfront exited abnormally." 1>&2
    exit -1
fi

cc "$CFILE" -o "$SOUNDEXE"
if [ $? -ne 0 ]; then
    echo "Compiling $CFILE exited abnormally." 1>&2
    exit -1
fi

"$SOUNDEXE"
if [ $? -ne 0 ]; then
    echo "executing $CFILE exited abnormally." 1>&2
    exit -1
fi

if [ ! -f "$WAVFILE" ]; then
    echo "Somehow, $WAVFILE was not generated." 1>&2
    exit -1
fi

bladeenc "$WAVFILE" "$MP3FILE"
if [ $? -ne 0 ]; then
    echo "bladeenc mp3 encoder exited abnormally." 1>&2
    exit -1
fi

if [ ! -f "$MP3FILE" ]; then
    echo "Somehow, $MP3FILE was not generated." 1>&2
    exit -1
fi

id3tool -t "$SONGTITLE" -a "$ALBUMNAME" -r "$ARTIST" -y "$YEAR" -G "$GENRE" "$MP3FILE"

mv "$MP3FILE" "$FINALDIR"
