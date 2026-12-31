"""Print a range of the disassembly three to a line, or the callers of an address.
  py -3.11 tools/asm.py 8c027ccc 8c027d20        py -3.11 tools/asm.py -x 8c027ccc"""
import re, struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exe_text as x
L = open(os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/work/source/exe.asm").read().split("\n")
if sys.argv[1] == "-x":
    for a in sys.argv[2:]:
        r = [l for l in L if re.search(r"\b(0x)?" + a + r"\b", l[9:])]; print(a, *[l[:8] + " " + l[14:].strip() for l in r], sep="\n  ")
else:
    ad = {l[:8]: i for i, l in enumerate(L)}
    for a, z in zip(sys.argv[1::2], sys.argv[2::2]):
        r = L[ad[a]:ad[z]]; print("\n".join(" ".join(f"{q[:8]} {q[14:46].strip():30}" for q in r[k:k + 4]) for k in range(0, len(r), 4))); print()
