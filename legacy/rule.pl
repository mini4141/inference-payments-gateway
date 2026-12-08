#!/usr/bin/perl
# Legacy fee and review rule. Usage: perl rule.pl <amount_cents> <currency>
use strict; use warnings;
my ($amount, $currency) = @ARGV;
$currency = uc($currency);
my $rate = $amount < 10000 ? 0.030 : $amount < 100000 ? 0.025 : 0.020;
my $fee = int($amount * $rate + 0.5);
my %allowed = map { $_ => 1 } qw(USD EUR GBP IDR);
my $decision = ($amount >= 500000 || !$allowed{$currency}) ? "review" : "approve";
print "$fee $decision\n";
