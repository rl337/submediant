use strict;

package Submediant::Instrument;

sub new {
    my ($class, %args) = @_;

    # require a name attribute.
    return undef unless $args{name};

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
    return $_[0]->{bpm} || $_[0]->default_bpm;
}

sub name {
    return $_[0]->{name};
}

sub parse_line {
    return 0;
}

sub execute {
    return (0, 0);
}

sub duration {
    return 0.0;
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

sub setAttribute {
    my ($self, $key, $value) = @_;

    $self->{$key} = $value;
}

1;
