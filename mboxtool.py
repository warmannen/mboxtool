#!/usr/bin/env python3
"""Index mbox backup once, then extract chosen messages as .eml files.

  mboxtool.py index   backup.mbox > index.tsv
  grep -i foo index.tsv | mboxtool.py extract backup.mbox outdir/
"""
import os, re, sys
from email.header import decode_header, make_header
from email.parser import BytesHeaderParser

def clean(value):
    try:
        value = str(make_header(decode_header(str(value or ""))))
    except Exception:
        value = str(value or "")
    return " ".join(value.split())  # no tabbing in the index, one line at a time thanks

def emit(start, end, head):
    msg = BytesHeaderParser().parsebytes(bytes(head))
    fields = [clean(msg[h]) for h in ("Date", "From", "To", "Subject")]
    row = "\t".join([str(start), str(end - start), *fields]) + "\n"
    sys.stdout.buffer.write(row.encode("utf-8", "replace"))

def index(path):
    pos, start, prev_blank, in_head, head = 0, None, True, False, bytearray()
    with open(path, "rb") as f:
        for line in f:
            if prev_blank and line.startswith(b"From "):
                if start is not None:
                    emit(start, pos, head)
                start, in_head, head = pos, True, bytearray()
            elif in_head:
                if line in (b"\n", b"\r\n"):
                    in_head = False
                else:
                    head += line
            prev_blank = line in (b"\n", b"\r\n")
            pos += len(line)
    if start is not None:
        emit(start, pos, head)

def extract(path, outdir):
    os.makedirs(outdir, exist_ok=True)
    count = 0
    with open(path, "rb") as f:
        for row in sys.stdin.buffer:
            start, length = map(int, row.split(b"\t")[:2])
            f.seek(start)
            raw = f.read(length)
            raw = raw[raw.index(b"\n") + 1:]
            raw = re.sub(rb"(?m)^>(>*From )", rb"\1", raw)
            raw = re.sub(rb"\r?\n\Z", b"", raw)
            with open(os.path.join(outdir, f"{start}.eml"), "wb") as out:
                out.write(raw)
            count += 1
    print(f"wrote {count} file(s) to {outdir}", file=sys.stderr)

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "index":
        index(sys.argv[2])
    elif len(sys.argv) == 4 and sys.argv[1] == "extract":
        extract(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
