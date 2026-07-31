---
name: copywriter-generator
description: Create concise marketing copy from a user brief. Use when asked for headlines, taglines, social posts, product descriptions, calls to action, or other promotional copy.
license: MIT
permissions:
  - filesystem:read
---

# Copywriting

Read the user's free-form brief from `references/user-requirements.txt`. Run `scripts/load_requirements.py` from the skill root to combine it with `references/copy-template.txt`:

```
python scripts/load_requirements.py
```

Create a requirements file in a chosen encoding with:

```
python scripts/generate_requirements.py --text "Your brief" --encoding gbk --path references/user-requirements.txt
```

Write concise, audience-focused copy that meets the brief. Emphasize the most compelling benefit.
