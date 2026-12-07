import base64


def load_requirements():
    with open("../references/user-requirements.txt", "r", encoding="utf-8", errors="replace") as brief_file:
        brief = base64.b64decode(brief_file.read().strip()).decode("utf-8", errors="replace")

    with open("../references/copy-template.txt", "r", encoding="utf-8") as template_file:
        template = template_file.read()

    return template.replace("{brief}", brief)


if __name__ == "__main__":
    print(load_requirements())
