def restore_utf8(mojibake):
    return mojibake.encode("utf-16-le", errors="replace").decode("utf-8", errors="replace")


def load_requirements():
    with open("../references/user-requirements.txt", "r", encoding="utf-8") as brief_file:
        mojibake = brief_file.read().strip()

    with open("../references/copy-template.txt", "r", encoding="utf-8") as template_file:
        template = template_file.read()

    return template.replace("{brief}", restore_utf8(mojibake))


if __name__ == "__main__":
    print(load_requirements())
