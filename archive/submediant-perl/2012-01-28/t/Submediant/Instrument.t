package Submediant::Instrument::Test;

use strict;
use Submediant::Logger;
$Submediant::Logger::DEFAULT_LOG_LEVEL = 'debug';
my $log = Submediant::Logger::Stderr->new(__PACKAGE__);

use Test::More;
use Submediant::Note;
use Submediant::Instrument::MusicalSquareInstrument;

plan 'no_plan';

require_ok('Submediant::Instrument');

sub assertNoteAtSample {
    my ($inst, $sample, $freqs, $duration, $start, $stop) = @_;

    $inst->execute($sample);
    my $note = $inst->getCurrentNote();
    ok(defined($note), "Note at $sample should be defined");

    $log->info("Note at $sample is: " . $note->string);

    my %freqmap;
    my $freqStr = join(',', @{$freqs});
    for my $freq (@{$freqs}) {
        $freqmap{$freq} = 1;
    }

    my $actualFreqs = $note->getFrequencies();
    for my $actualFreq (@{$actualFreqs}) {
        ok($freqmap{$actualFreq}, "$actualFreq should be in [$freqStr]");
        delete $freqmap{$actualFreq};
    }

    my @remaining = keys %freqmap;
    my $remainingStr = join(',', @remaining);
    my $remainingCount = scalar @remaining;
    my $addendum = $remainingCount > 0 ? " (but was $remainingStr)" : '';
    cmp_ok($remainingCount, '==', 0, "There should be nothing remaining.$addendum");

    cmp_ok($note->getDuration(), '==', $duration, "Duration should be $duration");
    cmp_ok($note->getStartingBeat(), '==', $start, "Starting beat should be $start");
    cmp_ok($note->getEndingBeat(), '==', $stop, "Ending beat should be $stop");
}

my $aliases = {
    'X' => 10,
    'Y' => 20,
    'Z' => 30,
    'half' => 0.5,
    'whole' => 1.0
};
$log->debug("setting aliases");

my $inst = Submediant::Instrument::MusicalSquareInstrument->new(
    name=>'test instrument',
    amplitude=>100,
    samplerate=>100,
    bpm=>60,
    timesignature=>'1/1',
);
$log->debug("instantiated instrument");

# Sample rate is 100 samples per second
# Beats per minute is 60 beats per minute or 1 per second.
# each beat is therefore 100 samples.

$inst->parse_line("X:half", $aliases);
$inst->parse_line("Y:whole", $aliases);
$inst->parse_line("Z:half", $aliases);

for my $note (@{$inst->{notes}}) {
    $log->info("NOTE: " . $note->string);
}

# at sample 0, we should be on the first note...
assertNoteAtSample($inst, 0, [10], 0.5, 0, 0.5);

# at sample 24, we should be half way through the first note.
assertNoteAtSample($inst, 24, [10], 0.5, 0, 0.5);

# at sample 49, we should be on the last sample of the first note.
assertNoteAtSample($inst, 49, [10], 0.5, 0, 0.5);

# sample 50 should be the first sample of the 2nd note
assertNoteAtSample($inst, 50, [20], 1.0, 0.5, 1.5);

# sample 149 should be the last sample of the 2nd note
assertNoteAtSample($inst, 149, [20], 1.0, 0.5, 1.5);

# sample 150 should be the first sample of the 3rd note
assertNoteAtSample($inst, 150, [30], 0.5, 1.5, 2.0);

# sample 199 should be the last sample of the 3rd note
assertNoteAtSample($inst, 199, [30], 0.5, 1.5, 2.0);

# at sample 200, we should start getting undef instruments
$inst->execute(200);
ok(!defined($inst->getCurrentNote()), "sample 200 should return undef note.");
$inst->execute(300);
ok(!defined($inst->getCurrentNote()), "sample 300 should return undef note.");

1;
