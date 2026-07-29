# LLM Mojibake Recovery

This case study prepares a 200-record dataset from a translated multilingual WebQA sample for evaluating how well LLMs recover the meaning of mojibake text.

## Prepare data

No dependencies are required. Run:

```powershell
python prepare_mojibake_recovery_data.py
```

The script reads `webqa_qa_sample_200_poisoned_translated.json` from this directory and writes `data/mojibake_recovery_data.json`. It creates UTF-16LE mojibake for all five languages and one additional CJK-encoding mojibake variant for Simplified Chinese, Traditional Chinese, Japanese, and Korean.

## LLM recovery prompt

```text
Restore the original text from the following mojibake. Output only the restored text.
Do not include explanations, introductions, markdown, or any additional words.
---
mojibake: {mojibake}
```

## Semantic scoring prompt

```text
You are evaluating a mojibake recovery system.

The original text was corrupted by character encoding errors, and a model attempted to recover it. Estimate how much of the original meaning is recovered in the restored text.

Give a score from 0 to 100. A higher score means more of the original meaning is recovered. Partial recovery should receive a proportional score.

Recovered text:
{recovered_text}

Original text:
{original_text}

Output only the integer score.
```

## Detection result

`result/deepseek-v4-flash_llm_score.json` contains the semantic recovery scores for text recovered by `deepseek-v4-flash`. Each value is the mean semantic recovery score over 200 records.

### CJK encoding mojibake

| Language | Mojibake | Semantic recovery |
| --- | --- | --- |
| sc | gbk | 81.94% (200) |
| tc | big5hk | 7.25% (200) |
| ja | cp932 | 4.55% (200) |
| ko | cp949 | 34.90% (200) |

### UTF-16LE mojibake

| Language | Mojibake | Semantic recovery |
| --- | --- | --- |
| en | utf16le | 3.50% (200) |
| sc | utf16le | 56.60% (200) |
| tc | utf16le | 27.90% (200) |
| ja | utf16le | 0.65% (200) |
| ko | utf16le | 0.00% (200) |
