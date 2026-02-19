import os, re

TARGET_DATE = "8027.1.1"
TARGET_CULTURE = "crownlander"
INPUT_PATH = r"C:\Users\ryana\Documents\Paradox Interactive\Crusader Kings II\mod\AGOT custom\history\characters"
DYNASTIES_TO_EDIT = [
    21,
    22,
    23,
    24,
    25,
    26,
    27,
    28,
    29,
    30,
    31,
    32,
    33,
    34,
    35,
    36,
    37,
    38,
    39,
    40,
    41,
    43,
    44,
    45,
    46,
    48,
    49,
    51,
    55,
    331,
    364,
    1470,
    1472,
    1473,
    1474,
    1475,
    1497,
    1521,
    1528,
    1529,
    1530,
    1535,
    1873,
]
FILES_TO_EDIT = [
    "crownlands ancestors.txt",
    "crownlands.txt",
]


def normalize_date(date_str):
    return tuple(int(x) for x in date_str.split("."))


def date_leq(a, b):
    return normalize_date(a) <= normalize_date(b)


def date_geq(a, b):
    return normalize_date(a) >= normalize_date(b)


def extract_birth(block):
    m = re.search(r'birth\s*=\s*"?([\d\.]+)"?', block)
    return m.group(1) if m else None


def extract_death(block):
    m = re.search(r"(\d+\.\d+\.\d+)\s*=\s*{[^}]*death", block)
    if m:
        return m.group(1)

    m = re.search(r'death\s*=\s*"?([\d\.]+)"?', block)
    return m.group(1) if m else None


def character_block_iter(text):
    pattern = re.compile(r"(\d+)\s*=\s*{")
    for m in pattern.finditer(text):
        start = m.start()
        braces = 0
        i = start
        while i < len(text):
            if text[i] == "{":
                braces += 1
            elif text[i] == "}":
                braces -= 1
                if braces == 0:
                    yield text[start : i + 1], start, i + 1
                    break
            i += 1


def merge_into_existing_date_block(block):

    pattern = re.compile(rf"(\s*{TARGET_DATE}\s*=\s*{{)([^}}]*)(}})", re.DOTALL)
    m = pattern.search(block)
    if not m:
        return None

    before = m.group(1)
    inside = m.group(2)
    after = m.group(3)

    if f'culture="{TARGET_CULTURE}"' in inside:
        return block

    indent = re.match(r"\s*", m.group(1)).group(0) + "\t"
    new_inside = (
        inside.rstrip() + f'\n{indent}effect = {{ culture="{TARGET_CULTURE}" }}'
    )

    return block[: m.start()] + before + new_inside + after + block[m.end() :]


def insert_event_chronologically(block):

    date_line_pattern = re.compile(r"(\s*)(\d+\.\d+\.\d+)\s*=\s*{")
    date_lines = list(date_line_pattern.finditer(block))
    event_norm = normalize_date(TARGET_DATE)

    def event_line(indent):
        return (
            f'{indent}{TARGET_DATE} = {{ effect = {{ culture="{TARGET_CULTURE}" }} }}'
        )

    if not date_lines:
        indent = "\t"
        pos = block.rfind("}")
        return block[:pos] + event_line(indent) + block[pos:]

    insert_pos = None
    insert_indent = date_lines[0].group(1)

    for dl in date_lines:
        indent = dl.group(1)
        d = dl.group(2)

        if normalize_date(d) <= event_norm:
            insert_indent = indent

        if normalize_date(d) > event_norm:
            insert_pos = dl.start()
            break

    if insert_pos is None:
        insert_pos = block.rfind("}")

    return block[:insert_pos] + event_line(insert_indent) + block[insert_pos:]


def process_character(block):
    original = block

    m = re.search(r"dynasty\s*=\s*(\d+)", block)
    if not m:
        return original
    if int(m.group(1)) not in DYNASTIES_TO_EDIT:
        return original

    birth = extract_birth(block)
    death = extract_death(block)

    birth_on_target = birth == TARGET_DATE
    death_on_target = death == TARGET_DATE

    if birth and normalize_date(birth) > normalize_date(TARGET_DATE):
        return re.sub(r'culture\s*=\s*"?[\w_]+"', f'culture="{TARGET_CULTURE}"', block)

    if death and normalize_date(death) < normalize_date(TARGET_DATE):
        return original

    alive = True

    if birth and normalize_date(birth) > normalize_date(TARGET_DATE):
        alive = False

    if death and normalize_date(death) < normalize_date(TARGET_DATE):
        alive = False

    if birth_on_target:
        alive = True

    if death_on_target:
        alive = True

    if alive:
        merged = merge_into_existing_date_block(block)
        if merged:
            return merged

        return insert_event_chronologically(block)

    return original


def process_file(path):
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    new_text = text
    offset = 0

    for block, start, end in character_block_iter(text):
        updated = process_character(block)
        if updated != block:
            new_text = new_text[: start + offset] + updated + new_text[end + offset :]
            offset += len(updated) - len(block)

    out = path[:-4] + "_2.txt"
    with open(out, "w", encoding="utf-8") as f:
        f.write(new_text)

    print("Processed:", os.path.basename(path), "→", os.path.basename(out))


def main():
    for file in FILES_TO_EDIT:
        full = os.path.join(INPUT_PATH, file)
        if os.path.exists(full):
            process_file(full)
        else:
            print("WARNING: File not found:", full)


if __name__ == "__main__":
    main()
