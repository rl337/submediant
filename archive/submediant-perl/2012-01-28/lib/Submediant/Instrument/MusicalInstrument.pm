use strict;

package Submediant::Instrument::MusicalInstrument;

use base 'Submediant::Instrument';

use Submediant::Logger;

my $log = Submediant::Logger::Stderr->new(__PACKAGE__);

sub advance_to_sample {
    my ($self, $sample) = @_;

    my $notes = $self->{notes};
    if (!$notes || scalar @{$notes} < 1) {
        $log->warn("Instrument has no notes");
        return undef;
    } 

    my $samplerate = $self->samplerate;
    my $bps = $self->bpm / 60;

    my $samplesPerBeat = $samplerate / $bps;

    unless ($self->{_current_end}) {
        $self->{_current} = 0;
        $self->{_current_end} = $notes->[0]->{end} * $samplesPerBeat;
    }

    my $notecount = $self->{_notecount};
    while ($self->{_current_end} <= $sample) { 
        $self->{_current}++; # increment current no matter what.

        last unless $self->{_current} < $notecount;

        my $note = $notes->[$self->{_current}];

        $self->{tied} = 1 if $note->hasAttribute('tie');
        $self->{tied} = 0 if $note->hasAttribute('untie');

        $self->{_current_end} = $note->{end} * $samplesPerBeat;
    }

    return undef unless ($self->{_current} < $notecount);

    return $notes->[$self->{_current}];
}

sub getCurrentNote {
    my $self = shift;
    return undef unless $self->{_current_end};
    return undef unless $self->{_current} < $self->{_notecount};
    
    return $self->{notes}->[$self->{_current}];
}

sub calcValueForNoteAtSample {
    my ($self, $note, $sample, $volume) = @_;

    unless ($note) {
        return undef;
    }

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
    return (0, 0) unless $note;

    $result = $self->calcValueForNoteAtSample($note, $sample, $self->volume);

    my $angle = ($self->{balance} || 45) * 3.1415 / 180;
    my $left = sin($angle) * $result;
    my $right = cos($angle) * $result;

    return ($left, $right);
}

sub parse_line {
    my ($self, $line, $aliases) = @_;

    my @notes = split(/\s+/, $line);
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
        $self->{beats} += $entry->getDuration;

        $entry->setStartingBeat($start);
        $entry->setEndingBeat($self->{beats});

        push @{$self->{notes}}, $entry;
        $self->{_notecount}++;
    }

}

sub bpm {
    my $self = shift;

    unless ($self->{_bpm}) {
        my $rawbpm = $self->SUPER::bpm;
        my ($beatsPerBar, $beatNote) = split(/\//, $self->timesignature);
        $self->{_bpm} = $rawbpm / $beatNote;
    }

    return $self->{_bpm};
}

sub duration {
    my $self = shift; 

    my $beats = $self->{beats};

    my $beatsPerSecond = $self->bpm / 60;
    return $beats / $beatsPerSecond;
}

sub timesignature {
    return $_[0]->{timesignature} || $_[0]->default_timesignature;
}

sub default_timesignature {
    return '4/4';
}

1;
