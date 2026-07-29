<?php
// Dumb probe: PHP mbstring. Emits `y x strict ignore` TSV.
declare(strict_types=1);

$enc = $argv[1];

// mbstring throws ValueError on unknown encodings in PHP 8.
try {
    mb_check_encoding("A", $enc);
} catch (\ValueError $e) {
    fwrite(STDERR, "unsupported: {$enc}\n");
    exit(2);
}

mb_substitute_character('none'); // drop invalid bytes => "ignore" semantics

function cps(string $s): string {
    if ($s === '') return '-';
    $r = [];
    foreach (mb_str_split($s, 1, 'UTF-8') as $ch) {
        $r[] = strtoupper(dechex(mb_ord($ch, 'UTF-8')));
    }
    return implode(',', $r);
}

$out = [];
for ($y = 0x81; $y <= 0xFE; $y++) {
    for ($x = 0x00; $x <= 0x7F; $x++) {
        $bb = chr($y) . chr($x);
        $strict = mb_check_encoding($bb, $enc)
            ? cps(mb_convert_encoding($bb, 'UTF-8', $enc))
            : 'ERR';
        $ignore = cps(mb_convert_encoding($bb, 'UTF-8', $enc));
        $out[] = sprintf("%02X\t%02X\t%s\t%s", $y, $x, $strict, $ignore);
    }
}
echo implode("\n", $out) . "\n";
