package Submediant::Logger;

use strict;

my $DEFAULT_LOG_LEVEL = 'debug';
my $DEFAULT_SHORTNAME_LENGTH = 20;

my %_loglevels = (
    debug => 0,
    info => 1,
    warn => 2,
    error => 3
);

sub new {
    my ($class, %args) = @_;

    my $self = bless \%args, $class;
    $self->{name} = 'default' unless $self->{name};

    my $rawname = $self->{name};
    my $namelen = length($rawname);
    if ($namelen > $DEFAULT_SHORTNAME_LENGTH) {
        $self->{shortname} = substr($self->{name}, $namelen - $DEFAULT_SHORTNAME_LENGTH);
    } else {
        $self->{shortname} = $self->{name};
    }

    return $self;
}

sub level {
    my $self = shift @_;
    
    my $level = $self->{level} || 'undefined';
    unless ($level =~ /debug|info|warn|error/) {
        $self->{level} = $level = $DEFAULT_LOG_LEVEL;
    }

    return $level;
}

sub debug {
    $_[0]->_log('debug', $_[1]);
}

sub info {
    $_[0]->_log('info', $_[1]);
}

sub warn {
    $_[0]->_log('warn', $_[1]);
}

sub error {
    $_[0]->_log('error', $_[1]);
}

sub _log {
    my ($self, $level, $msg) = @_;

    my $mylevelval = $_loglevels{$self->level} || 0;
    my $levelval = $_loglevels{$level} || 0;

    return unless $levelval >= $mylevelval;

    my $time = time();
    $self->log($level, $time, $msg);
}

sub log {
    my ($self, $level, $time, $msg);
}

1;

package Submediant::Logger::Stderr;

use base 'Submediant::Logger';

sub log {
    my ($self, $level, $time, $msg) = @_;

    my $localtime = localtime($time);
    print STDERR sprintf("%s [%${DEFAULT_SHORTNAME_LENGTH}s] %s %s\n", $localtime, $self->{shortname}, uc $level, $msg);   
}

1;
