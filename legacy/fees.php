<?php
// Legacy fee engine (billing job, v2). Usage: php fees.php <amount_minor> <currency> <monthly_volume_minor>
// Prints "<percentage_fee> <fixed_fee> <total_fee>" in minor units, or "unsupported".
$EXP   = array('USD' => 2, 'EUR' => 2, 'GBP' => 2, 'IDR' => 0, 'JPY' => 0);
$FIXED = array('USD' => 30, 'EUR' => 25, 'GBP' => 20, 'IDR' => 500, 'JPY' => 40);
$MIN_FEE = 50;
$CAP_FEE = 500000;

$amount   = (int)$argv[1];
$currency = strtoupper($argv[2]);
$volume   = (int)$argv[3];

if (!isset($EXP[$currency]) || $amount < 0 || $volume < 0) { echo "unsupported\n"; exit(0); }

$unit  = pow(10, $EXP[$currency]);
$major = $amount / $unit;                 // float on purpose: this is how the old job did it
if ($major < 100)       { $rate = 0.030; }
elseif ($major < 1000)  { $rate = 0.025; }
else                    { $rate = 0.020; }

$vmajor = $volume / $unit;
if ($vmajor >= 100000)     { $discount = 0.20; }
elseif ($vmajor >= 10000)  { $discount = 0.10; }
else                       { $discount = 0.0; }

$pct   = (int)floor($amount * $rate * (1 - $discount) + 0.5);
$total = $pct + $FIXED[$currency];
if ($total < $MIN_FEE) { $total = $MIN_FEE; }
if ($total > $CAP_FEE) { $total = $CAP_FEE; }
echo $pct . " " . $FIXED[$currency] . " " . $total . "\n";
