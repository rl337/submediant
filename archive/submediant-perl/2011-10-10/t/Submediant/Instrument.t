package Submediant::Instrument::Test;

use Test::More;
use strict;

plan 'no_plan';

require_ok('Submediant::Instrument');

my $inst = Submediant::Instrument->new(
    amplitude=>100,
    samplerate=>10,
    bpm=>60,
    notes=>[[10, 0.5,], [20, 1,], [30, 1.5,]]
);

cmp_ok($inst->frequency(0), '==', 10, 'Frequency at sample 0 should be 10.');
cmp_ok($inst->frequency(5), '==', 10, 'Frequency at sample 5 should be 10.');
cmp_ok($inst->frequency(6), '==', 20, 'Frequency at sample 6 should be 20.');
cmp_ok($inst->frequency(10), '==', 20, 'Frequency at sample 10 should be 20.');
cmp_ok($inst->frequency(11), '==', 30, 'Frequency at sample 11 should be 30.');
cmp_ok($inst->frequency(15), '==', 30, 'Frequency at sample 15 should be 30.');
cmp_ok($inst->frequency(16), '==', 0.00, 'Frequency at sample 16 should be 0.');


done_testing();

1;
