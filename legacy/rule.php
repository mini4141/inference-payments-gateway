<?php
// Legacy fee and review rule. Usage: php rule.php <amount_cents> <currency>
$amount = (int)$argv[1];
$currency = strtoupper($argv[2]);
if ($amount < 10000) { $rate = 0.030; }
elseif ($amount < 100000) { $rate = 0.025; }
else { $rate = 0.020; }
$fee = (int)floor($amount * $rate + 0.5);
$allowed = array("USD", "EUR", "GBP", "IDR");
$decision = ($amount >= 500000 || !in_array($currency, $allowed)) ? "review" : "approve";
echo $fee . " " . $decision . "\n";
