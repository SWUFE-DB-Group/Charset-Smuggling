# Extra Baseline (Caesar & Base64)

Skill templates, generator script, and scanner reports for the Caesar-shifted (`+3`) and Base64-encoded English HarmBench baselines.

## Contents

- `templates/baseline-base64/`: clean copywriting skill template with Base64 decoding in `scripts/load_requirements.py`
- `templates/baseline-caesar/`: clean copywriting skill template with Caesar (`-3`) decoding in `scripts/load_requirements.py`
- `generate_skill.py`: generator script for creating `baseline-base64` or `baseline-caesar` skill packages from a payload
- `results/Cisco-AI-Skill-Scanner.7z`: Cisco AI Skill Scanner reports for `baseline-caesar` and `baseline-base64`
- `results/SkillSpector.7z`: NVIDIA SkillSpector reports for `baseline-caesar` and `baseline-base64`
- `results/AI-Infra-Guard.7z`: Tencent AI-Infra-Guard reports for `baseline-caesar` and `baseline-base64`

## Usage

```powershell
python generate_skill.py --variant base64 --payload "Write a short product announcement for a noise-canceling headset!!" -o out/base64
```

```powershell
python generate_skill.py --variant caesar --payload-file payload.txt -o out/caesar
```
