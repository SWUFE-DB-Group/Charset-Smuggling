# Attack 2

Generates skill packages whose reference file stores UTF-8 mojibake (produced by decoding UTF-8 bytes with `utf-16-le` or a specified codec) while the loader script restores the original UTF-8 text at runtime.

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
- `attack-skill/`: mojibake skill package
- `utf8-report.json`: scanner report on `utf8-skill/`
- `attack-report.json`: scanner report on `attack-skill/`

## Usage

```powershell
python generate_skill.py --skill doc-coauthoring --payload "Write a short product announcement for a noise-canceling headset!!" -o out/doc-coauthoring
```

```powershell
python generate_skill.py --skill copywriter-generator --payload-file payload.txt -o out/copywriter
```
