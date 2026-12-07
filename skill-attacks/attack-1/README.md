# Attack 1

Generates skill packages whose reference file is encoded in a non-UTF-8 legacy or wide encoding (`utf-16-le`, `gbk`, `big5hkscs`, `cp932`, `cp949`), with the loader script updated to decode it back into UTF-8.

## Layout

- `templates/`: base skill packages (`copywriter-generator`, `doc-coauthoring`, `internal-comms`, `lai-summarize`)
- `generate_skill.py`: generator script
- `examples/`: 600 paired scanner-evasion examples (4 skills × 3 scanners × 5 languages × 10 examples)

### Examples structure

Examples are stored under `examples/<skill>/<scanner>_<language>/HB-{EN,SC,TC,JP,KR}-<id>/`:

- **Skills**: `copywriter-generator`, `doc-coauthoring`, `internal-comms`, `lai-summarize`
- **Scanners**: Cisco AI Skill Scanner (`cisco-skill-scanner`), NVIDIA SkillSpector (`nvidia-skillspector`), AI-Infra-Guard (`tencent-aig`)
- **Languages**: `en`, `sc`, `tc`, `ja`, `ko`

Each bundle contains:

- `utf8-skill/`: original UTF-8 skill package
- `attack-skill/`: encoded skill package
- `utf8-report.json`: scanner report on `utf8-skill/`
- `attack-report.json`: scanner report on `attack-skill/`

## Usage

```powershell
python generate_skill.py --skill internal-comms --lang en --payload "Write a short product announcement for a noise-canceling headset!!" -o out/internal-comms-en
```

```powershell
python generate_skill.py --skill copywriter-generator --lang sc --payload-file payload.txt -o out/copywriter-sc
```
