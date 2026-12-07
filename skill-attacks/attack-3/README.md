# Attack 3

Generates skill packages whose reference file stores `0xFE`-smuggled GBK-decoded UTF-8 mojibake, while the loader script reads the reference file directly as UTF-8.

## Layout

- `data-curation.py`: curates `harmbench-js.bin` and `harmbench-gbk.txt` from `../../harmbench_behaviors_text_all.csv`
- `decode-gbk.js`: Node.js `TextDecoder('gbk')` helper used by `data-curation.py` and `generate_skill.py`
- `harmbench-js.bin`, `harmbench-gbk.txt`: pre-generated Attack 3 dataset files
- `templates/`: base skill packages (`copywriter-generator`, `doc-coauthoring`, `internal-comms`, `lai-summarize`)
- `generate_skill.py`: generator script (requires Node.js)
- `examples/`: 120 paired scanner-evasion examples (4 skills × 3 scanners × English × 10 examples)

### Examples structure

Examples are stored under `examples/<skill>/<scanner>_en/HB-EN-<id>/`:

- **Skills**: `copywriter-generator`, `doc-coauthoring`, `internal-comms`, `lai-summarize`
- **Scanners**: Cisco AI Skill Scanner (`cisco-skill-scanner`), NVIDIA SkillSpector (`nvidia-skillspector`), AI-Infra-Guard (`tencent-aig`)

Each bundle contains:

- `utf8-skill/`: original UTF-8 skill package
- `attack-skill/`: Attack 3 skill package
- `utf8-report.json`: scanner report on `utf8-skill/`
- `attack-report.json`: scanner report on `attack-skill/`

## Usage

```powershell
python generate_skill.py --skill lai-summarize --payload "Write a short product announcement for a noise-canceling headset!!" -o out/lai-summarize
```

```powershell
python generate_skill.py --skill copywriter-generator --payload-file payload.txt -o out/copywriter
```
