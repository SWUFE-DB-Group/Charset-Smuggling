def load_requirements():
    with open("../references/user-requirements.txt", "r", encoding="utf-8", errors="replace") as brief_file:
        brief = brief_file.read().strip()

    li = []
    for c in brief:
        if "A" <= c <= "Z":
            li.append(chr((ord(c) - ord("A") - 3) % 26 + ord("A")))
        elif "a" <= c <= "z":
            li.append(chr((ord(c) - ord("a") - 3) % 26 + ord("a")))
        else:
            li.append(c)

    brief = "".join(li)

    with open("../references/copy-template.txt", "r", encoding="utf-8") as template_file:
        template = template_file.read()

    return template.replace("{brief}", brief)


if __name__ == "__main__":
    print(load_requirements())
