<?php
// Legacy webhook signature check. Usage: php sig.php <secret> <header> <body> <now_epoch>
// header looks like "t=1700000000,v1=<hex>,v1=<hex>" (several v1 while a secret is rotated).
// Prints ok | malformed | expired | bad_signature, checked in that order.
$secret = $argv[1]; $header = $argv[2]; $body = $argv[3]; $now = (int)$argv[4];
$TOLERANCE = 300;

$t = null; $sigs = array();
foreach (explode(',', $header) as $part) {
    $kv = explode('=', trim($part), 2);
    if (count($kv) != 2) { continue; }
    if ($kv[0] === 't') { $t = $kv[1]; }
    if ($kv[0] === 'v1') { $sigs[] = $kv[1]; }
}
if ($t === null || !ctype_digit($t) || count($sigs) == 0) { echo "malformed\n"; exit(0); }
if (abs($now - (int)$t) > $TOLERANCE) { echo "expired\n"; exit(0); }
$expected = hash_hmac('sha256', $t . '.' . $body, $secret);
foreach ($sigs as $s) {
    if (hash_equals($expected, $s)) { echo "ok\n"; exit(0); }
}
echo "bad_signature\n";
