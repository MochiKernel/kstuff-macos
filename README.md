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

## What this fork adds

| File | Purpose |
| :--- | :--- |
| **[BUILDING-MACOS.md](BUILDING-MACOS.md)** | Build `kstuff.elf` on macOS with Homebrew LLVM, step by step. |
| **[docs/how-kstuff-works.md](docs/how-kstuff-works.md)** | Short study notes on how kstuff works, with real code excerpts and a diagram. |
| **Makefile** (macOS block) | Auto-detects macOS and switches the host toolchain. Linux builds are untouched. |
| **[scripts/check-kernel-elf.py](scripts/check-kernel-elf.py)** | Fails the build if the kstuff loader could not relocate a kernel part. |

The official build recipe (Ubuntu + PS5 Payload SDK) stays in the
[build workflow](.github/workflows/build.yml) and the
[upstream build docs](https://github.com/EchoStretch/kstuff-ng#building-from-source).

> [!WARNING]
> A bad build can panic the console. Keep a known-good `kstuff.elf`, close all
> games, and test by hand before adding a new build to an autoloader. The macOS
> output is compiled with a different toolchain than the official one, so test
> it on your own console before trusting it.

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
