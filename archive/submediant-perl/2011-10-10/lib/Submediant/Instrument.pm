use strict;

package Submediant::Instrument;

sub new {
    my ($class, %args) = @_;

    my $self = bless \%args, $class;

    return $self;
}

sub samplerate {
    return $_[0]->{samplerate} || $_[0]->default_samplerate;
}

sub volume {
    return $_[0]->{volume} || $_[0]->default_volume;
}

sub bpm {
    my $self = shift;
    
    unless ($self->{_bpm}) {
        my $rawbpm = $self->{bpm} || $self->default_bpm;

        # The math in this program assumes one beat is a whole note, so effective bpm is
        # divided by the beat note...
        my ($beatsPerMeasure, $beatNote) = split(/\//, $self->timesignature);
        $beatNote = 4 unless $beatNote;

        $self->{_bpm} = $rawbpm / $beatNote;
    }

    return $self->{_bpm};

}

sub parse_line {
    return 0;
}

sub timesignature {
    return $_[0]->{timesignature} || $_[0]->default_timesignature;
}

sub execute {
    return (0, 0);
}

sub default_samplerate {
    return 44100;
}

sub default_volume {
    return 8000;
}

sub default_bpm {
    return 120;
}

sub default_timesignature {
    return '4/4';
}

sub setAttribute {
    my ($self, $key, $value) = @_;

    $self->{$key} = $value;
}

1;
