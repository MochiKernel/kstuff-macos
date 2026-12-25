#!/usr/bin/env python3
"""Check that load_kelf() in src/core/core_main.c can load the kernel parts.

load_kelf() only applies DT_RELA relocations of type R_X86_64_64, GLOB_DAT and
RELATIVE. It skips PLT and RELR relocations without a word, so a kernel part
that needs them builds fine and then crashes the console. Run from the
repository root:

    python3 scripts/check-kernel-elf.py src/kelf src/uelf/uelf.bin
"""
import re
import struct
import sys

PT_LOAD, PT_DYNAMIC = 1, 2
DT_STRTAB, DT_SYMTAB, DT_RELA, DT_RELASZ, DT_JMPREL, DT_RELR = 5, 6, 7, 8, 23, 36
R_64, R_GLOB_DAT, R_RELATIVE = 1, 6, 8


def loader_symbols():
    """Names load_kelf() can resolve: its own table and the offset list."""
    core = open("src/core/core_main.c", encoding="utf-8").read()
    table = re.search(r"const char\* symbols\[\] = \{(.*?)\n    \};", core, re.S)
    names = {n.lstrip(".") for n in re.findall(r'"([\w.]+)"\+zero', table[1])}
    offsets = open("src/core/offsets/offset_list.txt", encoding="utf-8").read()
    return names | set(re.findall(r"OFFSET\((\w+)\)", offsets))


def check(path, known):
    data = open(path, "rb").read()

    def read(fmt, offset):
        return struct.unpack_from("<" + fmt, data, offset)

    if data[:5] != b"\x7fELF\x02" or read("H", 18)[0] != 62:
        return ["not an x86-64 ELF file"]
    phoff, phnum = read("Q", 32)[0], read("H", 56)[0]
    headers = [read("IIQQQQQQ", phoff + 56 * i) for i in range(phnum)]
    loads = [h for h in headers if h[0] == PT_LOAD]
    size = (max(h[3] + h[6] for h in loads) + 4095) & ~4095

    def to_file(address):
        for h in loads:
            if h[3] <= address < h[3] + h[5]:
                return address - h[3] + h[2]
        raise ValueError("address %#x is not in the file" % address)

    dynamic = {}
    for h in headers:
        if h[0] == PT_DYNAMIC:
            for i in range(h[5] // 16):
                tag, value = read("QQ", h[2] + 16 * i)
                dynamic.setdefault(tag, value)

    problems = set()
    if DT_JMPREL in dynamic:
        problems.add("PLT relocations (an unexpected external function call)")
    if DT_RELR in dynamic:
        problems.add("RELR relocations")
    for i in range(dynamic.get(DT_RELASZ, 0) // 24):
        where, info, addend = read("QQq", to_file(dynamic[DT_RELA]) + 24 * i)
        kind = info & 0xFFFFFFFF
        if kind not in (R_64, R_GLOB_DAT, R_RELATIVE):
            problems.add("relocation type %d" % kind)
            continue
        if where + 8 > size:
            problems.add("relocation outside the image at %#x" % where)
        if kind == R_RELATIVE:
            continue
        symbol = to_file(dynamic[DT_SYMTAB]) + 24 * (info >> 32)
        start = to_file(dynamic[DT_STRTAB]) + read("I", symbol)[0]
        name = data[start:data.index(b"\0", start)].decode()
        if read("Q", symbol + 8)[0]:
            problems.add("%s is defined here, but the loader adds no base" % name)
        elif name not in known:
            problems.add("%s is unknown to the loader" % name)
        if kind == R_GLOB_DAT and addend:
            problems.add("%s has an addend" % name)
    return sorted(problems)


def main():
    known = loader_symbols()
    failed = False
    for path in sys.argv[1:]:
        problems = check(path, known)
        print("%s: %s" % (path, "loadable" if not problems else "NOT loadable"))
        for problem in problems:
            print("  - " + problem)
        failed = failed or bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
