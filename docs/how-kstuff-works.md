# How kstuff works — short study notes

Personal notes for understanding kstuff-ng as a whole, not just the macOS build.
They simplify a lot; the source is the real reference. Line references point at
this tree. Everything here is GPL-3, same as the rest of the repo.

## The one-sentence idea

The PS5 refuses to run anything the secure processor hasn't signed. kstuff does
not break that signing. It sits **between the kernel and the secure processor**
and answers "yes, this is fine" for fake packages (FPKG) and fake-signed ELFs
(FSELF), using keys it planted itself.

## 1. How it gets in

kstuff is not an exploit. Something else (the exploit + a payload loader like
`elfldr`) already has kernel read/write and runs `kstuff.elf` as a payload. The
loader hands over the primitives; `main()` just unpacks them and calls into the
core:

```c
/* src/main.c */
payload_args_t* args = payload_get_args();     /* rw pipe + kernel base from the loader */
...
int rv = core_main(args->sys_dynlib_dlsym,
                   args->rwpair[0], args->rwpair[1],
                   (uintptr_t)&bootstrap,
                   args->kdata_base_addr);
```

**Takeaway:** no kernel R/W of its own, no exploit. It is the stage *after* the jailbreak.

## 2. Three places code runs

This is the part that trips people up. kstuff builds three separate programs and
embeds the last two as raw bytes inside `kstuff.elf`:

| Part | Built from | Runs as | Job |
| :--- | :--- | :--- | :--- |
| **payload** | `src/main.c`, `src/core/`, `src/fpkg/`, `src/ldr/` | normal userland process | sets everything up, patches ShellCore/ShellUI, installs FPKG patches |
| **kelf** | `src/kelf.asm` | **ring-0 kernel code** | the raw gadget chains that run in kernel context |
| **uelf** | `src/uelf/*.c` | code mapped into the **secure path**, FPU allowed | the actual crypto: fake keys, PFS decrypt, verifyImage answers |

`load_kelf()` in `src/core/core_main.c` is a tiny ELF loader: it copies each
`PT_LOAD`, then applies only three relocation types and resolves a fixed list of
kernel symbols by name. (This is exactly what `scripts/check-kernel-elf.py`
re-checks, because anything else silently panics.)

```c
/* src/core/core_main.c — load_kelf(), simplified */
if ((uint32_t)oia[1] == 1 || (uint32_t)oia[1] == 6)   /* R_X86_64_64 / GLOB_DAT */
    kpoke64(kptr+oia[0], oia[2]+value);               /* patch in a resolved symbol */
else if ((uint32_t)oia[1] == 8)                       /* R_X86_64_RELATIVE */
    kpoke64(kptr+oia[0], mapped_kptr+oia[2]);
else
    die();                                            /* anything else = refuse */
```

## 3. The hook trick: debug watchpoints

kstuff does **not** overwrite the secure functions. It puts **hardware debug
watchpoints** (the CPU's DR0–DR3 registers) on them. When the PS5 kernel calls
one, the CPU raises a debug/breakpoint fault, and kstuff's own `int1`/`int3`
handlers take over, inspect the request, and often answer it without the real
function running.

```c
/* src/core/core_main.c — the handlers are resolved from the live IDT */
uint64_t int1_handler;   /* #DB  — debug exception  */
uint64_t int3_handler;   /* #BP  — breakpoint        */
uint64_t int13_handler;  /* #GP  — general protection */
```

Why watchpoints instead of patching bytes? The secure code is checked and
re-loaded; a byte patch would be noticed or reverted. A watchpoint leaves the
bytes untouched and still catches every call.

## 4. Faking the answer

Once a call is intercepted, two things make fakes pass:

- **Fake keys** (`src/uelf/fakekeys.c`). kstuff registers its own PFS keys in a
  shared bitmask and later claims them. When the game asks PFS to decrypt an
  FPKG, kstuff feeds back a key it already knows.

```c
/* src/uelf/fakekeys.c — grab the lowest free slot, lock-free */
int key_idx = 63 - __builtin_clzll(mask ^ mask1);
memcpy(shared_area.key_data[key_idx], key_data, 32);
```

- **Faked verifyImage / clear-key / XTS-CMAC handling** (`src/uelf/fpkg.c`,
  `pfs_crypto.c`). The secure module's "is this image genuine?" step is answered
  as success for a correctly-shaped fake, so the mount proceeds.

The crypto that backs this (RSA, AES-XTS, SHA-256) is why BearSSL and Intel
ISA-L Crypto are pulled in as submodules.

## 5. Making the menu cooperate

Kernel tricks alone don't show an FPKG on the home screen. The userland side
patches the system software:

- **ShellCore** — byte patches per firmware in `src/core/shellcore_patches/`
  (e.g. forcing the "app home launched" path, by ArkSama).
- **ShellUI** — `src/ldr/shellui_patch.c` watches for the UI process and patches
  it, retrying because the UI can restart.
- **app.db** — `patch_app_db()` fixes DRM entries so installed fake packages look right.

## 6. Why one file per firmware

Every kernel address kstuff needs (the IDT, the secure functions, gadgets)
moves between firmware versions. `src/core/offsets/` has one header per firmware
(`13_60.h`, etc.) and `offset_list.txt` is the master inventory. Picking the
wrong table is an instant panic — which is the whole reason the welcome message
prints the detected firmware.

## 7. Rest mode

Suspend/resume throws away the secure state, so kstuff saves what it needs before
sleep and re-installs the FPKG patch on wake (`src/fpkg/` and `src/uelf/fpkg_resume_worker.c`).
The `kstuff-ng: fpkg-resume:` log lines trace this.

## The whole flow

```mermaid
flowchart TD
    EXP[Exploit + payload loader<br/>gives kernel R/W] --> MAIN[main.c<br/>unpack args]
    MAIN --> CORE[core_main]
    CORE --> LOAD["load_kelf()<br/>map kelf + uelf into the kernel"]
    LOAD --> WP[Set debug watchpoints<br/>on secure functions]
    CORE --> SC[Patch ShellCore / ShellUI / app.db]
    CORE --> FPKG[Install FPKG patch<br/>with retries]

    subgraph RUN [When a fake package runs]
        direction TB
        CALL[PS5 calls a secure function] --> TRAP[CPU fault -> int1/int3 handler]
        TRAP --> FAKE[uelf: fake key /<br/>fake verifyImage success]
        FAKE --> OK[Call returns success<br/>mount / launch proceeds]
    end

    WP -.watchpoint armed.-> CALL
    FPKG -.-> CALL
```

## Where to read next

| You want to understand… | Start at |
| :--- | :--- |
| Boot and setup order | `src/main.c`, then `core_main()` in `src/core/core_main.c` |
| The kernel ELF loader | `load_kelf()` in `src/core/core_main.c` |
| The fake-key store | `src/uelf/fakekeys.c` + `shared_area.h` |
| FPKG decrypt / verify | `src/uelf/fpkg.c`, `src/uelf/pfs_crypto.c` |
| Menu patches | `src/core/shellcore_patches/`, `src/ldr/shellui_patch.c` |
| Per-firmware addresses | `src/core/offsets/offset_list.txt` |
