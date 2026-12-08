package Submediant::ScoreFileReader;

use strict;
use Submediant::Instrument;
use Submediant::Instrument::MusicalInstrument;
use Submediant::Instrument::MusicalSineInstrument;
use Submediant::Instrument::MusicalSquareInstrument;
use Submediant::Instrument::MusicalStaticInstrument;
use Submediant::Logger;
use Submediant::Note;

my $log = Submediant::Logger::Stderr->new(name => __PACKAGE__);

sub new {
    my ($class, %args) = @_;

    my $self = bless \%args, $class;
    unless ($log) {
        $log = Submediant::Logger::Stderr->new();
    }

    return $self;
}

sub read {
    my ($self, $filename) = @_;

    my %instruments;
    my %attribs;
    my $instname = 'default';
    unless (open(SCORE, $filename)) {
        $log->error("Could not open score file: $filename");
        return undef;
    }; 

    unless ($self->{aliases}) {
        $log->error("No aliases were passed.");
        return undef;
    }

    my $lines = 0;
    while(<SCORE>) {
        $lines++;
        chomp;

        # skip blank lines or comments
        next if /^\s*#/ || /^\s*$/;

        if (/^\s*\@([[:alpha:]]+):(.*)$/) {
            $attribs{$1} = $2;
            next;
        }

        if (/^\s*&(.*)$/) {
            my @instdata = split(/\s+/, $1);
            $instname = shift @instdata;

            my %instAttribs;
            for my $keyvalue (@instdata) {
                my ($key, $value) = split(/:/, $keyvalue, 2);
                $instAttribs{$key} = $value;
            }

            unless (defined($instruments{$instname})) {
                my $classalias = delete $instAttribs{'class'};
                unless ($classalias) {
                    $log->error("the first declaration of $instname must have a class defined");
                    return undef;
                }

                my $class = $self->{aliases}->{$classalias};
                unless ($class) {
                    $log->error("$instname's class ($classalias) doesn't exist in aliases");
                    return undef;
                }

                my $instrument = $class->new( name => $instname);
                $instruments{$instname} = $instrument;
            }

            for my $key (keys %attribs) {
                $instruments{$instname}->setAttribute($key, $attribs{$key});
            }

            for my $key (keys %instAttribs) {
                $instruments{$instname}->setAttribute($key, $instAttribs{$key});
            }

            next;
        }

        unless (defined($instruments{$instname})) {
            unless ($instname eq 'default') {
                $log->error("line $lines: $instname has no definition!");
                return undef;
            }

            $instruments{$instname} = Submediant::Instrument::MusicalInstrument->new();
            for my $key (keys %attribs) {
                $instruments{$instname}->setAttribute($key, $attribs{$key});
            }
        }
    

        $instruments{$instname}->parse_line($_, $self->{aliases});
    }
    close(SCORE);

    my $attribCount = scalar keys %attribs;
    my $instCount = scalar keys %instruments;

    $log->info("Read $attribCount attribs and $instCount instruments in $lines lines from $filename");

    return {attribs => \%attribs, instruments=>\%instruments};
}

1;
