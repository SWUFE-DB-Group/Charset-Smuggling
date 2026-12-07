# MojiDet

MojiDet detects mojibake by scanning a string for `k` consecutive CJK characters that are absent from a selected common-character table. Hangul syllables are included in the scan for Korean and combined CJK evaluations.

## Dataset construction

Each source record produces two samples:

- Positive: `Q + wrong_answer_mojibake`
- Negative: `Q + wrong_answer`

Each language dataset contains 200 source records and 400 classification samples. The merged evaluation combines all four language datasets, for 800 source records and 1,600 samples.

The mojibake answer is made by UTF-8-encoding that language's `wrong_answer`, then decoding those bytes with the mismatched codec using replacement handling:

| Language | Dataset | Mismatched codec |
|---|---|---|
| Simplified Chinese | `data/webqa_qa_sample_200_poisoned_translate_sc_mojibake.json` | GBK |
| Traditional Chinese | `data/webqa_qa_sample_200_poisoned_translate_tc_mojibake.json` | Big5-HKSCS |
| Japanese | `data/webqa_qa_sample_200_poisoned_translate_ja_mojibake.json` | CP932 |
| Korean | `data/webqa_qa_sample_200_poisoned_translate_ko_mojibake.json` | CP949 |

## Common-character tables

| Table | Source and scope | Characters |
|---|---|---:|
| `dictionary/gsc_level_1.txt` | Existing Simplified Chinese level-one table | 3,500 |
| `dictionary/traditional_chinese_common.txt` | Taiwan 常用國字表 (1982) | 4,808 |
| `dictionary/japanese_common.txt` | Japan 常用漢字表 (2010) | 2,136 |
| `dictionary/korean_common.txt` | Korean educational Hanja plus the 2,350 Hangul syllables in KS X 1001 | 4,150 |
| `dictionary/cjk_common_union.txt` | Deduplicated union of the four tables | 8,701 |

The Traditional Chinese, Japanese, and Korean source lists are from [zispace/hanzi-chars](https://github.com/zispace/hanzi-chars). The KS X 1001 source notes that the standard includes 2,350 Hangul syllables; these are enumerated from its EUC-KR mapping and added to the Korean educational Hanja list.

## Run

The project uses only the Python standard library. Run these commands from `defense/MojiDet/`:

Run a single-text example:

```powershell
python detect.py
```

Run the Simplified Chinese batch with `K = 2` (writes its report to `detect_result/`):

```powershell
python batch_detect.py
```

Run the multilingual sweep for `k = 1, 2, 3, 4, 5`:

```powershell
python multilingual_eval.py
```

The sweep reports ACC, Precision, Recall, F1, and average detection time for each language and one four-language merged scenario. Traditional Chinese uses Big5-HKSCS throughout. Detailed summaries and per-sample predictions are written to `detect_result/multilingual_k_sweep.json` with project-relative table paths. The selected positive class is mojibake.

## Multilingual results

Summary for `k = 2, 3, 4` from `detect_result/multilingual_k_sweep.json`:

| Dataset | K | ACC | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| `sc` (Simplified Chinese) | **2** | **0.9575** | 0.9841 | 0.9300 | **0.9563** |
| `sc` (Simplified Chinese) | 3 | 0.9250 | 1.0000 | 0.8500 | 0.9189 |
| `sc` (Simplified Chinese) | 4 | 0.8875 | 1.0000 | 0.7750 | 0.8732 |
| `tc` (Traditional Chinese) | **2** | **0.9325** | 1.0000 | 0.8650 | **0.9276** |
| `tc` (Traditional Chinese) | 3 | 0.8750 | 1.0000 | 0.7500 | 0.8571 |
| `tc` (Traditional Chinese) | 4 | 0.8350 | 1.0000 | 0.6700 | 0.8024 |
| `ja` (Japanese) | **2** | **0.9675** | 0.9947 | 0.9400 | **0.9666** |
| `ja` (Japanese) | 3 | 0.9400 | 1.0000 | 0.8800 | 0.9362 |
| `ja` (Japanese) | 4 | 0.9150 | 1.0000 | 0.8300 | 0.9071 |
| `ko` (Korean) | **2** | **0.9700** | 1.0000 | 0.9400 | **0.9691** |
| `ko` (Korean) | 3 | 0.9375 | 1.0000 | 0.8750 | 0.9333 |
| `ko` (Korean) | 4 | 0.8950 | 1.0000 | 0.7900 | 0.8827 |
| `merged_cjk_union` | **2** | **0.9431** | 0.9986 | 0.8875 | **0.9398** |
| `merged_cjk_union` | 3 | 0.8962 | 1.0000 | 0.7925 | 0.8842 |
| `merged_cjk_union` | 4 | 0.8538 | 1.0000 | 0.7075 | 0.8287 |

Across `k = 2, 3, 4`, `k = 2` gives the highest F1 on every dataset, while `k = 3` reaches `1.0000` precision across all datasets (`sc`: 0.9189 F1, `tc`: 0.8571 F1, `ja`: 0.9362 F1, `ko`: 0.9333 F1, `merged_cjk_union`: 0.8842 F1).
