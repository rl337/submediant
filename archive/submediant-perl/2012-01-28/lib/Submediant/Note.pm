use strict;

package Submediant::Note;

sub new {
    my ($class, %args) = @_;

    my $self = bless \%args, $class;

    return $self;
}

sub getFrequencies {
    my $self = shift;

    unless ($self->{_frequencies}) {
        my $notestr =  $self->{note} || 'A4';
        my @rawNotes = split(/,/, $notestr);
        my @freqs = map { $self->{aliases}->{$_} } @rawNotes;
        $self->{_frequencies} = \@freqs;
    }

    return $self->{_frequencies};
}

sub getDuration {
    my $self = shift;

    unless ($self->{_duration}) {
        my $duration = $self->{aliases}->{$self->{duration}};
        $self->{_duration} = $duration;
    }

    return $self->{_duration};
}

sub setStartingBeat {
    $_[0]->{start} = $_[1];
}

sub setEndingBeat {
    return $_[0]->{end} = $_[1];
}


sub getStartingBeat {
    return $_[0]->{start};
}

sub getEndingBeat {
    return $_[0]->{end};
}

sub getStartingSample {
    my ($self, $samplesPerBeat) = @_;

    return $self->{start} * $samplesPerBeat;
}

sub getEndingSample {
    my ($self, $samplesPerBeat) = @_;

    return $self->{end} * $samplesPerBeat;
}

sub getTotalSamples {
    my ($self, $samplesPerBeat) = @_;
    return ($self->{end} - $self->{start}) * $samplesPerBeat;
}

sub hasAttribute {
    my ($self, $attrib) = @_;

    unless ($self->{_attribs}) {
        my $attribstr = $self->{attribs};
        my @attribs = split(/,/, $attribstr);
        $self->{_attribs} = {};
        $self->{_attribs}->{$_} = 1 for @attribs;
    }

    return $self->{_attribs}->{$attrib};
}

sub string {
    my $self = shift;
    my $freqs = $self->getFrequencies();
    my $freqStr = join(',', @{$freqs});
    my $duration = $self->getDuration();
    my $attribs = join(',', keys %{$self->{_attribs}});

    return sprintf(
        "%s:%s[%f:%f]:%s",
        $freqStr,
        $duration,
        $self->getStartingBeat(),
        $self->getEndingBeat(),
        $attribs
    );
}

1;
