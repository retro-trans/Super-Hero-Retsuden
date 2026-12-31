"""Find runs of Shift-JIS text.  py -3.11 tools/sjis_scan.py FILE [min_chars]"""
import re, sys
PAT = re.compile(rb"(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e\xa1-\xdf\n])+")
JP = re.compile("[\u3040-\u30ff\u4e00-\u9fff]")
def scan(b, mn=3):
    for m in PAT.finditer(b):
        try: s = m.group().decode("cp932")
        except UnicodeDecodeError: s = m.group().decode("cp932", "replace")
        if len(JP.findall(s)) >= mn:
            yield m.start(), s
if __name__ == "__main__":
    b = open(sys.argv[1], "rb").read()
    for o, s in scan(b, int(sys.argv[2]) if len(sys.argv) > 2 else 3):
        print(f"{o:06x} {s!r}")
