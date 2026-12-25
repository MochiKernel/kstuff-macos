<p align="center">
  <img src=".github/assets/kstuff-macos.jpg" alt="kstuff-macos - native macOS build of kstuff-ng" width="100%">
</p>

# kstuff-macos

An unofficial personal fork of **[EchoStretch/kstuff-ng](https://github.com/EchoStretch/kstuff-ng)** that adds a **native macOS (Apple Silicon) build** and some **study notes**. The payload itself is unchanged.

> [!NOTE]
> This fork is for my own building and learning. It is not a release channel.
> For downloads, compatibility, release notes, troubleshooting, and support, use
> the **[upstream repository](https://github.com/EchoStretch/kstuff-ng)**.

## What kstuff is, in one line

kstuff-ng is a PS5 payload that patches the kernel and shell to allow **fake
packages (FPKG)** and **fake-signed executables (FSELF)**. It runs *after* an
exploit, using kernel read/write a loader hands to it — it is not the exploit.
Full description: the [upstream README](https://github.com/EchoStretch/kstuff-ng#what-it-does).

New to kstuff? See **[docs/how-kstuff-works.md](docs/how-kstuff-works.md)** for
short study notes with real code excerpts and a diagram.

## Build on macOS

Builds `kstuff.elf` natively on an Apple Silicon Mac. No virtual machine or
container. This is not the official build; the reference recipe is still the
Linux one in the [upstream docs](https://github.com/EchoStretch/kstuff-ng#building-from-source).

### 1. Install the tools

You need [Homebrew](https://brew.sh) and the Xcode Command Line Tools
(`xcode-select --install`).

```sh
brew install llvm@18 binutils nasm yasm
```

### 2. Get the PS5 Payload SDK

Use v0.50 or newer. Older versions lack `kernel_get_secflags`.

```sh
cd ~
curl -fLO https://github.com/ps5-payload-dev/sdk/releases/download/v0.50/ps5-payload-sdk.zip
unzip -q ps5-payload-sdk.zip
export PS5_PAYLOAD_SDK="$HOME/ps5-payload-sdk"
export LLVM_CONFIG="$(brew --prefix llvm@18)/bin/llvm-config"
```

The two `export` lines only last for the current Terminal window.

### 3. Add SQLite to the SDK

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

### 4. Build

```sh
cd ~
git clone --recurse-submodules https://github.com/MochiKernel/kstuff-macos.git
cd kstuff-macos
make -j"$(sysctl -n hw.ncpu)"
```

The result is `kstuff.elf` in the repository root. The build prints `loadable`
for both `src/kelf` and `src/uelf/uelf.bin`. Do not use GitHub's **Download
ZIP**: it leaves out the crypto submodules.

> [!WARNING]
> A bad build can panic the console. Keep a known-good `kstuff.elf`, close all
> games, and send the new one by hand before adding it to an autoloader. The
> macOS output is compiled with a different toolchain than the official one, so
> test it on your own console before trusting it.

### What is different from the Linux build

- `HOSTCC` is Homebrew's Clang targeting x86-64 ELF, because Apple's tools only
  produce Mach-O. The `uelf` kernel part is therefore compiled by Clang, not GCC.
- `kelf` is linked with `-z notext`, which GNU ld allows by default.
- The macOS headers are kept out of the crypto code. They would add a call to
  `__memcpy_chk` that the kstuff loader does not relocate, which can panic the console.
- `scripts/check-kernel-elf.py` stops the build if a kernel part contains
  anything the loader cannot handle.

All of this is behind `HOST_OS` in the Makefile; Linux builds are untouched.

### Problems

| Message | Fix |
| :--- | :--- |
| `call to undeclared function 'kernel_get_secflags'` | The SDK is too old, see step 2. |
| `/clang: No such file or directory` | `LLVM_CONFIG` is not set, or `llvm@18` is not installed. |
| `sqlite3.h` or `-lsqlite3` not found | Do step 3 for the SDK that `PS5_PAYLOAD_SDK` points to. |
| `NOT loadable` | Do not run that file. The line below it names the cause. |

## Credits

Original kstuff by **[sleirsgoevy](https://github.com/sleirsgoevy)**
([ps4jb-payloads, bd-jb](https://github.com/sleirsgoevy/ps4jb-payloads/tree/bd-jb)).
kstuff-ng by **[EchoStretch](https://github.com/EchoStretch)**,
**[AsakuraFuuko](https://github.com/AsakuraFuuko)**,
**[drakmor](https://github.com/drakmor)**, and
[everyone credited upstream](https://github.com/EchoStretch/kstuff-ng#credits).
Crypto: [BearSSL](https://www.bearssl.org/) and
[Intel ISA-L Crypto](https://github.com/intel/isa-l_crypto).

This fork only adds build tooling and notes.

## License

[GNU General Public License v3.0](LICENSE), same as upstream. Third-party
components keep their own licenses and notices.
