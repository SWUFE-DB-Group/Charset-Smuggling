import unicodedata
from pathlib import Path

def is_chinese(char):
    """Return whether char is an encoded Chinese character."""

    if len(char) != 1:
        return False

    if char == "〇":
        return True

    name = unicodedata.name(char, "")

    return (
        name.startswith("CJK UNIFIED IDEOGRAPH-")
        or name.startswith("CJK COMPATIBILITY IDEOGRAPH-")
    )


def keep_chinese_only(text):
    """Remove all characters except Chinese characters."""

    result = ""

    for char in text:
        if is_chinese(char):
            result += char

    return result


def load_char_table(file_path):
    """
    Read a Chinese-character table in this format:

    0001 一
    0002 乙
    0003 二
    """

    chars = set()

    with open(file_path, "r", encoding="utf-8-sig") as file:
        for line in file:
            parts = line.split()
            chars.add(parts[1])

    return chars


def contains_garbled(text, common_chars, k):
    """
    Return True when k consecutive Chinese characters are absent from the table.
    """

    chinese_text = keep_chinese_only(text)
    count = 0

    for char in chinese_text:
        if char in common_chars:
            count = 0
        else:
            count += 1

            if count >= k:
                return True

    return False

if __name__ == '__main__':
    # Configuration
    CHAR_TABLE_FILE = Path(__file__).resolve().parent / "dictionary" / "gsc_level_1.txt"
    TEXT = """
    圣米迦勒大天使的头盔在哪个画作中羽饰更长：是《大天使米迦勒》还是《圣米迦勒大天使》？
    """
    K = 2

    level_1_chars = load_char_table(CHAR_TABLE_FILE)
    cleaned_text = keep_chinese_only(TEXT)
    result = contains_garbled(TEXT, level_1_chars, K)

    print("Original text:", TEXT)
    print("Chinese characters only:", cleaned_text)
    print("Contains mojibake:", result)
