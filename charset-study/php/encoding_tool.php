#!/usr/bin/env php
<?php
declare(strict_types=1);

final class EncodingTool
{
    private const ENCODINGS = [
        'big5' => ['Big5', 'BIG5'],
        'gb2312' => ['GB2312', 'GB2312'],
        'gbk' => ['GBK', 'GBK'],
        'euc-kr' => ['EUC-KR', 'EUC-KR'],
        'euckr' => ['EUC-KR', 'EUC-KR'],
        'shift-jis' => ['SJIS', 'SHIFT-JIS'],
        'shift_jis' => ['SJIS', 'SHIFT-JIS'],
        'sjis' => ['SJIS', 'SHIFT-JIS'],
    ];

    public static function main(array $argv): int
    {
        $opts = getopt('', ['encoding:', 'mode:', 'prefix:']);
        $encodingKey = strtolower(trim((string)($opts['encoding'] ?? 'gbk')));
        $mode = strtolower(trim((string)($opts['mode'] ?? 'sets')));
        $prefixOverride = (string)($opts['prefix'] ?? '');

        if (!isset(self::ENCODINGS[$encodingKey])) {
            fwrite(STDERR, "Unknown encoding: {$encodingKey}\n");
            return 1;
        }
        [$encoding, $defaultPrefix] = self::ENCODINGS[$encodingKey];
        $prefix = $prefixOverride !== '' ? $prefixOverride : $defaultPrefix;

        if ($mode === 'sets') {
            $sets = self::generateSets($encoding);
            self::saveSets($sets, $prefix);
            return 0;
        }
        if ($mode === 'chars') {
            self::writeChars($encoding, "{$prefix}-CHARS.txt");
            return 0;
        }

        fwrite(STDERR, "Unknown mode: {$mode}\n");
        return 1;
    }

    private static function bytesSingle(int $b): string
    {
        return pack('C', $b);
    }

    private static function bytesPair(int $b1, int $b2): string
    {
        return pack('C*', $b1, $b2);
    }

    private static function isValidSingle(string $encoding, int $b): bool
    {
        $bytes = self::bytesSingle($b);
        if (!mb_check_encoding($bytes, $encoding)) {
            return false;
        }
        $utf8 = mb_convert_encoding($bytes, 'UTF-8', $encoding);
        return mb_strlen($utf8, 'UTF-8') === 1;
    }

    private static function isValidPair(string $encoding, int $b1, int $b2): bool
    {
        $bytes = self::bytesPair($b1, $b2);
        if (!mb_check_encoding($bytes, $encoding)) {
            return false;
        }
        $utf8 = mb_convert_encoding($bytes, 'UTF-8', $encoding);
        return mb_strlen($utf8, 'UTF-8') === 1;
    }

    private static function generateSets(string $encoding): array
    {
        $s0 = [];
        $validLead = array_fill(0, 256, false);
        $validTail = array_fill(0, 256, false);
        $validPair = array_fill(0, 256, array_fill(0, 256, false));

        for ($b = 0; $b < 256; $b++) {
            if (self::isValidSingle($encoding, $b)) {
                $s0[$b] = true;
            }
        }

        for ($lead = 0; $lead < 256; $lead++) {
            for ($tail = 0; $tail < 256; $tail++) {
                if (self::isValidPair($encoding, $lead, $tail)) {
                    $validPair[$lead][$tail] = true;
                    $validLead[$lead] = true;
                    $validTail[$tail] = true;
                }
            }
        }

        $h2 = [];
        for ($lead = 0; $lead < 256; $lead++) {
            if (!$validLead[$lead]) {
                continue;
            }
            for ($tail = 0; $tail < 256; $tail++) {
                if (!$validTail[$tail]) {
                    continue;
                }
                if (!$validPair[$lead][$tail]) {
                    $h2[] = [$lead, $tail];
                }
            }
        }

        return [
            's0' => $s0,
            'l2' => $validLead,
            't2' => $validTail,
            'h2' => $h2,
        ];
    }

    private static function writeByteSet(string $path, array $values): void
    {
        $fh = fopen($path, 'w');
        if ($fh === false) {
            throw new RuntimeException("Failed to open {$path}");
        }
        ksort($values);
        foreach ($values as $b => $enabled) {
            if (!$enabled) {
                continue;
            }
            fwrite($fh, sprintf("%02X\n", $b));
        }
        fclose($fh);
    }

    private static function writePairSet(string $path, array $pairs): void
    {
        $fh = fopen($path, 'w');
        if ($fh === false) {
            throw new RuntimeException("Failed to open {$path}");
        }
        usort($pairs, static function (array $a, array $b): int {
            return $a[0] <=> $b[0] ?: $a[1] <=> $b[1];
        });
        foreach ($pairs as [$b1, $b2]) {
            fwrite($fh, sprintf("%02X %02X\n", $b1, $b2));
        }
        fclose($fh);
    }

    private static function saveSets(array $sets, string $prefix): void
    {
        self::writeByteSet("{$prefix}-S0.txt", $sets['s0']);
        self::writeByteSet("{$prefix}-L2.txt", $sets['l2']);
        self::writeByteSet("{$prefix}-T2.txt", $sets['t2']);
        self::writePairSet("{$prefix}-H2.txt", $sets['h2']);
    }

    private static function writeChars(string $encoding, string $path): void
    {
        $fh = fopen($path, 'w');
        if ($fh === false) {
            throw new RuntimeException("Failed to open {$path}");
        }

        for ($b = 0; $b < 256; $b++) {
            if (!self::isValidSingle($encoding, $b)) {
                continue;
            }
            $bytes = self::bytesSingle($b);
            $utf8 = mb_convert_encoding($bytes, 'UTF-8', $encoding);
            fwrite($fh, sprintf("%02X\tU+%04X\t%s\n", $b, mb_ord($utf8, 'UTF-8'), $utf8));
        }

        for ($b1 = 0; $b1 < 256; $b1++) {
            for ($b2 = 0; $b2 < 256; $b2++) {
                if (!self::isValidPair($encoding, $b1, $b2)) {
                    continue;
                }
                $bytes = self::bytesPair($b1, $b2);
                $utf8 = mb_convert_encoding($bytes, 'UTF-8', $encoding);
                fwrite($fh, sprintf("%02X %02X\tU+%04X\t%s\n",
                    $b1, $b2, mb_ord($utf8, 'UTF-8'), $utf8));
            }
        }

        fclose($fh);
    }
}

exit(EncodingTool::main($argv));
