#!/usr/bin/perl

use strict;
use Submediant::WaveFileWriter;
use Submediant::ScoreFileReader;
use Submediant::AliasFileReader;
use Submediant::Logger;

$Submediant::Logger::DEFAULT_LOG_LEVEL = 'debug';

my $filename = shift @ARGV;
die "You must specify an output file." unless $filename;

my $aliasesfile = shift @ARGV;
die "You must specify an aliases file." unless $aliasesfile;

my $scorefile = shift @ARGV;
die "You must specify a score file." unless $scorefile;

my $log = Submediant::Logger::Stderr->new(level => 'debug');

my $aliasFileReader = Submediant::AliasFileReader->new(
    logger => $log
);
my $aliases = $aliasFileReader->read($aliasesfile);
die "Error while reading aliases" unless $aliases;

my $scoreFileReader = Submediant::ScoreFileReader->new(
    logger => $log,
    aliases=> $aliases
);
my $score = $scoreFileReader->read($scorefile);
die "Error while reading score" unless $score;

my $samplerate = $score->{attribs}->{samplerate} || 44100;
my $volume = $score->{attribs}->{volume} || 8000;
my $rawbpm = $score->{attribs}->{bpm} || 120;
my $timesignature = $score->{attribs}->{timesignature} || '4/4';

my ($beatsPerMeasure, $beatNote) = split(/\//, $timesignature);
$beatNote = 4 unless $beatNote;

# The math in this program assumes one beat is a whole note, so effective bpm is 
# divided by the beat note...
my $bpm = $rawbpm / $beatNote;

my @instobjs = values %{$score->{instruments}};
my $maxbeats = 0;
for my $instrument (@instobjs) {
    my $beats = $instrument->{beats};

    $maxbeats = $beats if ($beats > $maxbeats);
}

my $beatsPerSecond = $bpm / 60;
my $maxDuration = $maxbeats / $beatsPerSecond;
my $samples = $samplerate * $maxDuration;
$log->info("Beats per Second: $beatsPerSecond Total Beats: $maxbeats Duration: $maxDuration Total Samples: $samples");

my $samplesPerBeat = $samplerate / $beatsPerSecond;
$log->info("song Samples Per Beat: $samplesPerBeat");

my $fileWriter = Submediant::WaveFileWriter->new(
    logger => $log,
    duration => $maxDuration,
    samplerate => $samplerate,
    channels => 2
);

$fileWriter->open($filename) || die "could not open $filename";

# data chunk
for (my $i = 0; $i < $samples; $i++) {
    my ($lefttotal, $righttotal);
    for my $obj (@instobjs) {
        my ($left, $right) = $obj->execute($i);

        $lefttotal += $left;
        $righttotal += $right;
    }

    $fileWriter->write($lefttotal);
    $fileWriter->write($righttotal);

    if ($i % ($samplerate) == 0) {
        my $done = $i * 100 / $samples;
        $log->info(sprintf("sample: %d (%0.2f%%)", $i, $done));
    }
}
$fileWriter->close();
$log->info("done...");
