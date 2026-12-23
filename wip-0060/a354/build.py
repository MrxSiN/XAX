# Scratch: expand %X/$X lists and lit, assemble, add the batch header and the replace line.
import re, sys
sys.path.insert(0, "/tmp/claude-0/s/057629755247/scratchpad/a354")
import asm
src = open("closure.src").read() + open("main.src").read()
src = re.sub(r"%([VWOT])\b", lambda m: f"{m[1].lower()}p:P32, {m[1].lower()}v:V256, {m[1].lower()}m:M", src)
src = re.sub(r"\$([VWOT])\b", lambda m: f"{m[1].lower()}p {m[1].lower()}v {m[1].lower()}m", src)
def lit(m):
    data = m[2].encode().decode("unicode_escape").encode()
    out = []
    for i in range(0, len(data), 8):
        chunk = data[i:i + 8]
        out.append(f"{m[1]}op, ov, om = call @put8 op ov om #{int.from_bytes(chunk, 'little')} #{len(chunk)}")
    return "\n".join(out)
src = re.sub(r'^(\s*)lit "(.*)"$', lit, src, flags=re.M)
head = f"R {sys.argv[1]}\nF19\n"
open("closure.batch", "w").write(head + asm.assemble(src) + "replace F19 @main\n")
