use strict;

package Submediant::Instrument::MusicalInstrument;

use base 'Submediant::Instrument';

sub advance_to_sample {
    my ($self, $sample) = @_;

    my $notes = $self->{notes};

    my $samplerate = $self->samplerate;
    my $bps = $self->bpm / 60;

    my $samplesPerBeat = $samplerate / $bps;

    unless ($self->{_current_end}) {
        $self->{_current} = 0;
        $self->{_current_end} = $notes->[0]->{end} * $samplesPerBeat;
    }

    while (($self->{_current_end} <= $sample) && ($self->{_current} < $self->{_notecount}-1)) { 
        my $current = $self->{_current};

        my $note = $notes->[$current];

        $self->{tied} = 1 if $note->hasAttribute('tie');
        $self->{tied} = 0 if $note->hasAttribute('untie');
        $self->{_current}++;
        $self->{_current_end} = $notes->[$self->{_current}]->{end} * $samplesPerBeat;
    }

    return $notes->[$self->{_current}];
}

sub getCurrentNote {
    my $self = shift;
    return undef unless $self->{_current_end};
    
    return $self->{notes}->[$self->{_current}];
}

sub calcValueForNoteAtSample {
    my ($self, $note, $sample, $volume) = @_;

    my $freqs = $note->getFrequencies();
    my $result = 0;

    my $samplerate = $self->samplerate;
    my $bps = $self->bpm / 60;
    my $samplesPerBeat = $samplerate / $bps;
    my $curr_sample = $sample - $note->getStartingSample($samplesPerBeat);;
    my $totalSamples = $note->getTotalSamples($samplesPerBeat);

    if ($curr_sample > $totalSamples) {
        return $result;
    }

    for my $freq (@{$freqs}) {
        next if $totalSamples < 1;
        $result += $self->tone_method($freq, $curr_sample, $totalSamples, $volume, $note);
    }

    return $result;
}

sub tone_method {
    return 0;
}

sub execute {
    my ($self, $sample) = @_;

    my $result = 0;
    my $note = $self->advance_to_sample($sample);
    if ($note) {
        $result = $self->calcValueForNoteAtSample($note, $sample, $self->volume);
    }

    my $angle = ($self->{balance} || 45) * 3.1415 / 180;
    my $left = sin($angle) * $result;
    my $right = cos($angle) * $result;

    return ($left, $right);
}

sub parse_line {
    my ($self, $line, $aliases) = @_;

    my @notes = split(/\s+/, $_);
    $self->{_notecount} += scalar @notes;
    for (@notes) {
        my ($note, $length, $attribs) = split(/:/, $_, 3);
        next unless $note;
        $length = 'quarter' unless $length;

        my $entry = Submediant::Note->new(
            aliases => $aliases,
            note => $note,
            duration => $length,
            attribs => $attribs,
        );

        my $start = $self->{beats} || 0.0;
        $self->{beats} += $entry->getDuration();

        $entry->setStartingBeat($start);
        $entry->setEndingBeat($self->{beats});

        push @{$self->{notes}}, $entry;
    }
}

1;
