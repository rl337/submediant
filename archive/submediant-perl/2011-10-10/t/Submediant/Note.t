package Submediant::Note::Test;

use Test::More;
use strict;

plan 'no_plan';

require_ok('Submediant::Note');

my %aliases = (
    'A' => 440,
    'X' => 880,
    '_' => 0,
    'whole' => 1.0,
    '1/4' => 0.25
);

my $note = Submediant::Note->new(
    aliases => \%aliases,
    note => 'A,X',
    duration => '1/4',
    attribs => 'A,B,C'
);

my $freqs = $note->getFrequencies();
cmp_ok(scalar @{$freqs}, '==', 2, 'There should be 2 frequencies');
cmp_ok($freqs->[0], '==', 440, 'first freq should be 440');
cmp_ok($freqs->[1], '==', 880, 'first freq should be 880');

cmp_ok($note->getDuration(), '==', 0.25, 'Duration should be exactly 1/4');
cmp_ok($note->hasAttribute('A'), '>', 0, 'Attribute A should exist.');
cmp_ok($note->hasAttribute('B'), '>', 0, 'Attribute B should exist.');
cmp_ok($note->hasAttribute('C'), '>', 0, 'Attribute C should exist.');
cmp_ok($note->hasAttribute('XYZ'), '==', 0, 'Attribute XYZ should not exist.');



1;
