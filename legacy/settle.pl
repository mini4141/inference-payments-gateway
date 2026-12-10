#!/usr/bin/perl
# Legacy nightly settlement batch. Reads CSV "merchant,currency,amount_minor" on stdin.
# Groups by merchant and currency, charges the same fee rule as fees.php (the volume
# discount comes from the group's own gross), prints "merchant,currency,count,gross,fees,net"
# sorted by merchant then currency, then "skipped=<n>" for bad lines.
use strict; use warnings;
my %EXP   = (USD => 2, EUR => 2, GBP => 2, IDR => 0, JPY => 0);
my %FIXED = (USD => 30, EUR => 25, GBP => 20, IDR => 500, JPY => 40);
my ($MIN_FEE, $CAP_FEE) = (50, 500000);

sub fee_total {
    my ($amount, $cur, $volume) = @_;
    my $unit  = 10 ** $EXP{$cur};
    my $major = $amount / $unit;
    my $rate  = $major < 100 ? 0.030 : $major < 1000 ? 0.025 : 0.020;
    my $vmajor = $volume / $unit;
    my $discount = $vmajor >= 100000 ? 0.20 : $vmajor >= 10000 ? 0.10 : 0.0;
    my $pct   = int($amount * $rate * (1 - $discount) + 0.5);
    my $total = $pct + $FIXED{$cur};
    $total = $MIN_FEE if $total < $MIN_FEE;
    $total = $CAP_FEE if $total > $CAP_FEE;
    return $total;
}

my (%groups, $skipped);
$skipped = 0;
while (my $line = <STDIN>) {
    $line =~ s/^\s+|\s+$//g;
    next if $line eq '';
    my ($merchant, $cur, $amount) = split /,/, $line;
    if (!defined $amount || $merchant eq '' ) { $skipped++; next; }
    $cur = uc($cur);
    if (!exists $EXP{$cur} || $amount !~ /^\d+$/) { $skipped++; next; }
    push @{ $groups{"$merchant\t$cur"} }, $amount + 0;
}
for my $key (sort keys %groups) {
    my ($merchant, $cur) = split /\t/, $key;
    my @amounts = @{ $groups{$key} };
    my ($gross, $fees) = (0, 0);
    $gross += $_ for @amounts;
    $fees  += fee_total($_, $cur, $gross) for @amounts;
    print join(',', $merchant, $cur, scalar(@amounts), $gross, $fees, $gross - $fees), "\n";
}
print "skipped=$skipped\n";
