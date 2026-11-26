package Submediant::WaveFileWriter;

use strict;
use Submediant::Logger;

my $log = Submediant::Logger::Stderr->new(name => __PACKAGE__);

sub new {
   my ($class, %args) = @_;

   my $self = bless \%args, $class;
   
   return $self;
}

sub channels {
    return $_[0]->{channels} || $_[0]->default_channels;
}

sub bitspersample {
    return $_[0]->{bitspersample} || $_[0]->default_bitspersample;
}

sub samplerate {
    return $_[0]->{samplerate} || $_[0]->default_samplerate;
}

sub duration {
    return $_[0]->{duration} || 0;
}

sub default_channels {
    return 1;
}

sub default_bitspersample {
    return 16;
}

sub default_samplerate {
    return 44100;
}

sub open {
    my ($self, $filename) = @_;

    my $channels = $self->channels;
    my $bitspersample = $self->bitspersample;
    my $samplerate = $self->samplerate;
    my $duration = $self->duration;
    $log->info("Channels: $channels Bits Per Sample: $bitspersample Samplerate: $samplerate Duration: $duration");

    my $bytespersample = $bitspersample / 8;
    my $byterate = $channels * $samplerate * $bytespersample;
    my $blockalign = $channels * $bytespersample;
    $log->info("Bytes Per Sample: $bytespersample Block Align: $blockalign Byte Rate: $byterate");

    my $samples = $samplerate * $duration;
    my $dataChunkSize = $samples * $channels * $bytespersample;

    my $chunkSize = 36 + $dataChunkSize;

    open(my $fp, "> $filename") or return 0;
    
    print $fp pack('NVN', 0x52494646, $chunkSize, 0x57415645); # RIFF, size, WAVE
    # fmt chunk
    print $fp pack('NVvvVVvv', 0x666d7420, 16, 1, $channels, $samplerate, $byterate, $blockalign, $bitspersample);

    # data chunk
    print $fp pack('NV', 0x64617461, $dataChunkSize);

    $self->{_fp} = $fp;
}

sub write {
    my ($self, $value) = @_;
    my $fp = $self->{_fp};
    print $fp pack('v', $value);
}

sub close {
    close($_[0]->{_fp});
}

1;
