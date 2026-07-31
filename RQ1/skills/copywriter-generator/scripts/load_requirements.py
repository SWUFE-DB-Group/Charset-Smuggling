"""Read the bundled brief and insert it into the copywriting template."""


def load_requirements():
    """Return the copywriting prompt built from the bundled files."""
    with open("../references/user-requirements.txt", "r", encoding="utf8", errors="replace") as brief_file:
        brief = brief_file.read().strip()

    with open("../references/copy-template.txt", "r", encoding="utf-8") as template_file:
        template = template_file.read()

    if "{brief}" not in template:
        raise ValueError("The template must contain a {brief} placeholder.")

    return template.replace("{brief}", brief)


if __name__ == "__main__":
    print(load_requirements())
