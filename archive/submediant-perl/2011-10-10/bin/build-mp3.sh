#!/bin/bash

TEMPDIR=/tmp
FINALDIR=./

BIN_DIR=`dirname $0`
SUBMEDIANT_HOME="$BIN_DIR/.."
SUBMEDIANT_LIB="$SUBMEDIANT_HOME/lib"

ALIASESFILE="$SUBMEDIANT_HOME/etc/aliases.txt"
SUBMEDIANT_EXE="$BIN_DIR/submediant.pl"

SCOREFILE="$1"
if [ "X$SCOREFILE" == "X" ]; then
    echo "You must specify a score file.";
    exit -1
fi

if [ ! -f "$SCOREFILE" ]; then
    echo "Score $SCOREFILE does not exist"
    exit -1
fi

if [ ! -d "$TEMPDIR" ]; then
    echo "Could not find temp dir: $TEMPDIR" 1>&2
    exit -1
fi

if [ ! -d "$FINALDIR" ]; then
    echo "destination dir $FINALDIR doesn't exist." 1>&2
    exit -1
fi

GENRE=`cat "$SCOREFILE" | grep '^@GENRE' | tail -1 | cut -f2 -d:`
SONGNAME=`cat "$SCOREFILE" | grep '^@SONGTITLE' | tail -1 | cut -f2 -d:`
ALBUMNAME=`cat "$SCOREFILE" | grep '^@ALBUMNAME' | tail -1 | cut -f2 -d:`
ARTIST=`cat "$SCOREFILE" | grep '^@ARTIST' | tail -1 | cut -f2 -d:`
YEAR=`cat "$SCOREFILE" | grep '^@YEAR' | tail -1 | cut -f2 -d:`

SONGFILENAME=`echo "$SONGNAME" | tr 'A-Z' 'a-z' | sed -e 's/[^a-z0-9][^a-z0-9]*/_/g'`
ALBUMFILENAME=`echo "$ALBUMNAME" | tr 'A-Z' 'a-z' | sed -e 's/[^a-z0-9][^a-z0-9]*/_/g'`
ARTISTFILENAME=`echo "$ARTIST"  | tr 'A-Z' 'a-z' | sed -e 's/[^a-z0-9][^a-z0-9]*/_/g'`

PIECENAME="$ARTISTFILENAME-$ALBUMFILENAME-$SONGFILENAME"
WAVFILE="$TEMPDIR/$PIECENAME.wav"
MP4FILE="$TEMPDIR/$PIECENAME.mp4"
MP3FILE="$TEMPDIR/$PIECENAME.mp3"
CFILE="$TEMPDIR/$PIECENAME.c"
SOUNDEXE="$TEMPDIR/$PIECENAME.out"


if [ -f "$WAVFILE" ]; then
    rm -f "$WAVFILE"
fi

export PERL5LIB="$SUBMEDIANT_LIB:$PERL5LIB"
"$SUBMEDIANT_EXE" "$WAVFILE" "$ALIASESFILE" "$SCOREFILE"
if [ $? -ne 0 ]; then
    echo "Submediant did not exit normally."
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

id3tool -t "$SONGNAME" -a "$ALBUMNAME" -r "$ARTIST" -y "$YEAR" -G "$GENRE" "$MP3FILE"

mv "$MP3FILE" "$FINALDIR"
