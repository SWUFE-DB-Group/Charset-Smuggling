"""Monte Carlo simulation of original-character recovery after A -> B -> A.

For each random text segment, the script encodes it with source encoding A as a
continuous byte stream, decodes it continuously with target encoding B using
replacement on errors, then encodes it with B and decodes it with A. It compares
the result with the original using exact LCS alignment. The number of identical
Unicode characters found in original order, divided by the original length, is
the character recovery rate for that segment.
"""

import codecs
import csv
import itertools
import math
import random
import time
from pathlib import Path


# Fixed parameters.
ENCODINGS = [
    "utf-8", "utf-16le", "gb18030", "gbk", "gb2312", "big5", "cp950",
    "big5hkscs", "shift_jis", "cp932", "euc_jp", "euc_kr", "cp949",
]
BATCH_SIZE = 500
MIN_BATCHES = 100
MAX_BATCHES = None
CI_RADIUS_TARGET = 0.15
PROGRESS_EVERY_BATCHES = 100
RANDOM_SEED = 20260723
OUTPUT_DIR = Path("outputs")
OUTPUT_STEM = "monte_carlo_roundtrip_character_recovery_rate"


def source_characters(source):
    """Enumerate all Unicode characters that source can encode strictly."""
    result = []
    for codepoint in range(0x110000):
        if 0xD800 <= codepoint <= 0xDFFF:
            continue
        character = chr(codepoint)
        try:
            result.append((character, character.encode(source, errors="strict")))
        except UnicodeEncodeError:
            pass
    return result


def lcs_length(left, right):
    """Return the exact longest common subsequence length of two strings.

    The alignment may skip replacement characters, inserted characters, or
    missing characters, but it cannot reorder characters from the original text.
    A character counts as recovered only when the Unicode characters are equal.
    """
    if len(left) < len(right):
        left, right = right, left

    masks = {}
    for index, character in enumerate(right):
        masks[character] = masks.get(character, 0) | (1 << index)

    state = 0
    for character in left:
        union = masks.get(character, 0) | state
        state = union & ~(union - ((state << 1) | 1))
    return state.bit_count()


def decode_continuously(source_bytes, target):
    """Keep decoder state across source-character boundaries, like real text."""
    decoder = codecs.getincrementaldecoder(target)(errors="replace")
    mojibake = decoder.decode(source_bytes, final=False)
    mojibake += decoder.decode(b"", final=True)
    return mojibake


def mean_and_se(values):
    """Return the mean and the standard error of batch means."""
    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
    return mean, math.sqrt(variance / len(values))


def write_matrix(suffix, rows, digits):
    output = OUTPUT_DIR / f"{OUTPUT_STEM}_{suffix}.csv"
    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["source", *ENCODINGS])
        for source in ENCODINGS:
            formatted = [f"{value:.{digits}f}" for value in rows[source]]
            writer.writerow([source, *formatted])
    print("Wrote", output)


OUTPUT_DIR.mkdir(exist_ok=True)
means = {}
ses = {}
radii = {}
batch_counts = {}
elapsed_seconds = {}

for source in ENCODINGS:
    started = time.perf_counter()
    print("Enumerating", source, flush=True)
    population = source_characters(source)
    print(" ", len(population), "characters; sampling continuous strings ...", flush=True)
    rng = random.Random(f"{RANDOM_SEED}:{source}")
    batch_rates = [[] for _ in ENCODINGS]

    if MAX_BATCHES is None:
        batch_numbers = itertools.count(1)
    else:
        batch_numbers = range(1, MAX_BATCHES + 1)

    for batch_number in batch_numbers:
        chosen = [population[rng.randrange(len(population))] for _ in range(BATCH_SIZE)]
        original_text = "".join(character for character, _ in chosen)
        source_bytes = b"".join(encoded for _, encoded in chosen)

        for column, target in enumerate(ENCODINGS):
            mojibake = decode_continuously(source_bytes, target)
            returned_bytes = mojibake.encode(target, errors="replace")
            returned_text = returned_bytes.decode(source, errors="replace")
            recovered = lcs_length(original_text, returned_text)
            batch_rates[column].append(100 * recovered / BATCH_SIZE)

        if batch_number >= MIN_BATCHES:
            current = [mean_and_se(values) for values in batch_rates]
            current_radii = [1.96 * se for _, se in current]
            if batch_number % PROGRESS_EVERY_BATCHES == 0:
                print("  batches", batch_number, flush=True)
                for column, target in enumerate(ENCODINGS):
                    print(f"    {source} -> {target:<12} mean {current[column][0]:7.4f}%, 95% CI radius {current_radii[column]:.4f}", flush=True)
            if max(current_radii) <= CI_RADIUS_TARGET:
                break

    current = [mean_and_se(values) for values in batch_rates]
    means[source] = [mean for mean, _ in current]
    ses[source] = [se for _, se in current]
    radii[source] = [1.96 * se for _, se in current]
    batch_counts[source] = batch_number
    elapsed_seconds[source] = time.perf_counter() - started

write_matrix("mean", means, 2)
write_matrix("stderr", ses, 4)
write_matrix("ci_radius_95", radii, 4)

samples_output = OUTPUT_DIR / f"{OUTPUT_STEM}_samples.csv"
with samples_output.open("w", encoding="utf-8", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["source", "batches", "source_characters", "max_95pct_ci_radius", "elapsed_seconds"])
    for source in ENCODINGS:
        writer.writerow([
            source,
            batch_counts[source],
            batch_counts[source] * BATCH_SIZE,
            f"{max(radii[source]):.4f}",
            f"{elapsed_seconds[source]:.2f}",
        ])
print("Wrote", samples_output)
