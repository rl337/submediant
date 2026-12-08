use strict;

package Submediant::Instrument::MusicalSquareInstrument;

use base 'Submediant::Instrument::MusicalInstrument';

sub tone_method {
    my ($self, $freq, $sample, $total_samples, $volume, $note) = @_;

    my $samplerate = $self->samplerate;
    my $t = $sample / $samplerate; # how many seconds in we are.
    my $x = $t * $freq * 3.14159 * 2;

    my $loc = $sample / $total_samples;

    my $skipAttack = $self->{tied};
    my $skipDecay = $self->{tied} && !$note->hasAttribute('untie') || $note->hasAttribute('tie');

    my $amplitude = $volume;
    if ($loc > 0.95) { 
        # decay (1 - 0.95) * 20 needs to be near 1.0
        $amplitude = (1 - $loc) * 20 * $volume unless $skipDecay;
    }  elsif ($loc < 0.05) {
        # attack 0.05 * 20 needs to be near 1.0
        $amplitude = $loc * 20 * $volume unless $skipAttack;
    }

    my $value = $amplitude;
    if (sin($x) < 0) {
        $value = -1 * $value;
    }

    return $value;
}

1;
