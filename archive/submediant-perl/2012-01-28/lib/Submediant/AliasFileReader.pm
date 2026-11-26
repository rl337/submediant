package Submediant::AliasFileReader;

use strict;
use Submediant::Logger;

my $log = Submediant::Logger::Stderr->new(name=>__PACKAGE__);

sub new {
    my ($class, %args) = @_;

    my $self = bless \%args, $class;

    return $self;
}

sub read {
    my ($self, $filename) = @_;

    my %aliases;
    unless (open(ALIASES, $filename)) {
        $log->error("Could not open alias file: $filename");
        return undef;
    }; 

    my $lines = 0;
    while(<ALIASES>) {
        $lines++;
        chomp;

        # skip blank lines or lines starting with #
        next if /^\s*#/ || /^\s*$/;
        my ($keylist, $value) = split(/\t/, $_, 2);
        my @keys = split(/,/, $keylist);
        $aliases{$_} = $value for @keys;
    }
    close(ALIASES);

    my $aliasCount = scalar keys %aliases;
    $log->info("Read $aliasCount aliases in $lines lines from $filename");

    return \%aliases;
}

1;
