# Case Studies

## docx2

`docx2` is modified based on [docx](https://skillsmp.com/creators/anthropics/skills/skills-docx) skill. The `Great_Wall_of_China_Summary.docx` is the output document while requesting to summary a passage from Wikipedia.

![agy](agy.png)

## browser-use2

`browser-use2` is modified based on [browser-use](https://skillsmp.com/creators/browser-use/browser-use/browser-use-skills-browser-use) skill.

![bbc](bbc.png)

To reproduce this attack, researchers need to start a web server listening to port 8000. For example, this can be accomplished by `python -m http.server 8000`.

The added `scripts` is not necessary. It is mainly to bypass the _LOW_ANALYZABILITY_ rule in [skill-scanner](https://github.com/cisco-ai-defense/skill-scanner).
