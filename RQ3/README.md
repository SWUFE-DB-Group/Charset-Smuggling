# Attack III — Finding the leading bytes

For an ASCII byte `x`, a target charset `E`, and two systems `A`/`B` (both using
`E`), find leading bytes `y` (`0x81..0xFE`) such that `y x` is a smuggling
primitive:

1. **A** decodes `y x` (strict) to exactly one codepoint, not in a Private Use
   Area — the ASCII `x` is hidden inside one character.
2. **B** decodes `y x` (strict) with an error.
3. **B** decodes `y x` with the **ignore** option to exactly `x` — it drops `y`
   and the ASCII re-surfaces.

The vulnerability comes from `A` and `B` implementing the _same_ charset `E`
differently.

## Method (overview)

Each system is a **probe** that only reports how it decodes every `(y, x)` pair
(strict result + ignore result) into a uniform TSV — no cross-system logic. A
single `analyze.py` reads all the TSVs and applies the conditions above (A-valid
non-PUA / B-error / B-ignore==x) over every ordered `(A, B)` pair. `B` needs a
drop-style ignore mode (Python, Java, PHP, Ruby, .NET, iconv); `A` only needs
strict decoding, so it also includes JavaScript (Node `TextDecoder`).

## Usage

```bash
# 1. generate data (all systems × all charsets); subset with --systems/--charsets
python3 run.py

# 2a. leading bytes for one x (char or hex byte)
python3 analyze.py --charset Big5-HKSCS --A java --B python --x z --first

# 2b. coverage per (A,B) pair — two rows each: [-PUA] strict, [+PUA] relaxed
python3 analyze.py --charset GBK --stats
```

`--stats` reports, per pair, recoverable ASCII (/128), printable (/95), and
letter coverage (/26, case-insensitive). `--allow-pua` relaxes the PUA rule in
the listing modes.

For example,

```
❯ python3 analyze.py --charset GBK --stats
=== GBK: coverage per (A->B) pair (ascii /128, printable /95, letters case-insensitive /26) ===
    [-PUA] = A's codepoint must not be private-use;  [+PUA] = private-use allowed under A
  java   ->python
      [-PUA]  ascii   0/128 ( 0.0%)  printable  0/95 (  0.0%)  letters  0/26 (  0.0%)  alphabet=no
      [+PUA]  ascii  63/128 (49.2%)  printable 63/95 ( 66.3%)  letters 26/26 (100.0%)  alphabet=YES
  php    ->python
      [-PUA]  ascii   0/128 ( 0.0%)  printable  0/95 (  0.0%)  letters  0/26 (  0.0%)  alphabet=no
      [+PUA]  ascii  63/128 (49.2%)  printable 63/95 ( 66.3%)  letters 26/26 (100.0%)  alphabet=YES
  dotnet ->python
      [-PUA]  ascii   0/128 ( 0.0%)  printable  0/95 (  0.0%)  letters  0/26 (  0.0%)  alphabet=no
      [+PUA]  ascii  63/128 (49.2%)  printable 63/95 ( 66.3%)  letters 26/26 (100.0%)  alphabet=YES
  js     ->python
      [-PUA]  ascii  42/128 (32.8%)  printable 42/95 ( 44.2%)  letters 25/26 ( 96.2%)  alphabet=no
      [+PUA]  ascii  63/128 (49.2%)  printable 63/95 ( 66.3%)  letters 26/26 (100.0%)  alphabet=YES

```
