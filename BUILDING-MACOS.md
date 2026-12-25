# Building kstuff-ng on macOS

Personal notes for building `kstuff.elf` natively on an Apple Silicon Mac. No
virtual machine or container is needed. This is not an official kstuff-ng build;
the reference recipe is still the Linux one in the [README](README.md#building-from-source).

## 1. Install the tools

You need [Homebrew](https://brew.sh) and the Xcode Command Line Tools
(`xcode-select --install`).

```sh
brew install llvm@18 binutils nasm yasm
```

## 2. Get the PS5 Payload SDK

Use v0.50 or newer. Older versions lack `kernel_get_secflags`.

```sh
cd ~
curl -fLO https://github.com/ps5-payload-dev/sdk/releases/download/v0.50/ps5-payload-sdk.zip
unzip -q ps5-payload-sdk.zip
export PS5_PAYLOAD_SDK="$HOME/ps5-payload-sdk"
export LLVM_CONFIG="$(brew --prefix llvm@18)/bin/llvm-config"
```

The two `export` lines only last for the current Terminal window.

## 3. Add SQLite to the SDK

```sh
curl -fLO https://www.sqlite.org/2024/sqlite-amalgamation-3460100.zip
unzip -q sqlite-amalgamation-3460100.zip
cd sqlite-amalgamation-3460100
"$PS5_PAYLOAD_SDK/bin/prospero-clang" -O2 -fPIC \
  -DSQLITE_THREADSAFE=1 -DSQLITE_OMIT_LOAD_EXTENSION -c sqlite3.c -o sqlite3.o
mkdir -p "$PS5_PAYLOAD_SDK/target/user/homebrew/lib"
"$PS5_PAYLOAD_SDK/bin/prospero-ar" rcs \
  "$PS5_PAYLOAD_SDK/target/user/homebrew/lib/libsqlite3.a" sqlite3.o
cp sqlite3.h "$PS5_PAYLOAD_SDK/target/include/"
```

## 4. Build

```sh
cd ~
git clone --recurse-submodules https://github.com/cippy-9/kstuff-macos.git
cd kstuff-macos
make -j"$(sysctl -n hw.ncpu)"
```

The result is `kstuff.elf` in the repository root. The build should print
`loadable` for both `src/kelf` and `src/uelf/uelf.bin`.

Do not use GitHub's **Download ZIP**: it leaves out the crypto submodules.

## What is different from the Linux build

- `HOSTCC` is Homebrew's Clang targeting x86-64 ELF, because Apple's tools only
  produce Mach-O. The `uelf` kernel part is therefore compiled by Clang, not GCC.
- `kelf` is linked with `-z notext`, which GNU ld allows by default.
- The macOS headers are kept out of the crypto code. They would add a call to
  `__memcpy_chk` that the kstuff loader does not relocate, which can panic the console.
- `scripts/check-kernel-elf.py` stops the build if a kernel part contains
  anything the loader cannot handle.

Linux builds are not affected; all of this is behind `HOST_OS` in the Makefile.

## Before running it

A bad build can panic the console, so keep a known good `kstuff.elf`, close all
games, and send the new one by hand before you put it in an autoloader.

## Problems

| Message | Fix |
| :--- | :--- |
| `call to undeclared function 'kernel_get_secflags'` | The SDK is too old, see step 2. |
| `/clang: No such file or directory` | `LLVM_CONFIG` is not set, or `llvm@18` is not installed. |
| `sqlite3.h` or `-lsqlite3` not found | Do step 3 for the SDK that `PS5_PAYLOAD_SDK` points to. |
| `NOT loadable` | Do not run that file. The line below it names the cause. |
