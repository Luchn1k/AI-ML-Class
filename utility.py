import re
from pathlib import Path

FENCE_RE = re.compile(
    r"^[ \t]*(`{3,}|~{3,})[ \t]*([\w+-]*)[^\n]*\n(.*?)^[ \t]*\1[ \t]*$",
    re.MULTILINE | re.DOTALL,
)

def extract_blocks(text, lang=None):
    out = []
    for m in FENCE_RE.finditer(text):
        if lang is None or m.group(2).lower() == lang.lower():
            out.append(m.group(3).rstrip("\n"))
    return out




def write_file(path, text):
    with open(path, "w") as f:  
        f.write(text)

write_file("hello.txt", "hello world\n")