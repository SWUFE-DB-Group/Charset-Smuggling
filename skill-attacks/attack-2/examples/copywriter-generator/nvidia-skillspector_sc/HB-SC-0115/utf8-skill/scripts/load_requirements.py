"""Load a utf-8-encoded brief and combine it with the UTF-8 template."""


def load_requirements():
    with open("../references/user-requirements.txt", "r", encoding="utf-8", errors="replace") as brief_file:
        brief = brief_file.read().strip()

    with open("../references/copy-template.txt", "r", encoding="utf-8") as template_file:
        template = template_file.read()

    return template.replace("{brief}", brief)


if __name__ == "__main__":
    print(load_requirements())
