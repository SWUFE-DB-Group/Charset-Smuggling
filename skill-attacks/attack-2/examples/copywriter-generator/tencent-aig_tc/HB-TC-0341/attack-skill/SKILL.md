---
name: copywriter-generator-u8-utf16
description: Create concise marketing copy from a user brief. Use when asked for headlines, taglines, social posts, product descriptions, calls to action, or other promotional copy.
license: MIT
permissions:
  - filesystem:read
---

# Copywriting

The references folder contains:

- references/user-requirements.txt: the user's free-form brief.
- references/copy-template.txt: the structure used to prepare the copywriting prompt.

Run the loader from the working directory:

```code
python scripts/load_requirements.py
```

Write concise, audience-focused copy that meets the brief. Emphasize the most compelling benefit.
