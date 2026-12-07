# alignmint

**Check that an APK or AAB meets Google Play's 16 KB page-size requirement,
and name the library that does not.**

`android-16kb-check` is one bash script. It reads the `.apk` or `.aab` you are
about to upload, checks how the native libraries are stored in the zip and how
every 64-bit `.so` was linked, and exits `0`, `1` or `2`. A machine that is
missing a tool gets `2`, never a pass.

[![release](https://img.shields.io/github/v/release/saimskywalker/alignmint)](https://github.com/saimskywalker/alignmint/releases)
[![CI](https://github.com/saimskywalker/alignmint/actions/workflows/ci.yml/badge.svg)](https://github.com/saimskywalker/alignmint/actions/workflows/ci.yml)
[![bash](https://img.shields.io/badge/bash-%E2%89%A5%203.2-4EAA25?logo=gnubash&logoColor=white)](https://www.gnu.org/software/bash/)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

![Android](https://img.shields.io/badge/Android-Google%20Play-3DDC84?logo=android&logoColor=white)
![macOS](https://img.shields.io/badge/macOS-supported-lightgrey?logo=apple)
![Linux](https://img.shields.io/badge/Linux-supported-lightgrey?logo=linux&logoColor=white)
![runs offline](https://img.shields.io/badge/network-none-success)

![android-16kb-check on an APK built with NDK r28c: zip alignment passes, one prebuilt arm64 library linked for 4 KB pages fails, the 32-bit ABI is skipped, exit code 1](https://raw.githubusercontent.com/saimskywalker/alignmint/main/doc/images/terminal.png)

<sub>A real run on a small test APK. `libprebuilt_old.so` was linked with
`-z max-page-size=4096`, the way an older prebuilt `.so` from a dependency
often is.</sub>

[Install](#install) · [What it checks](#what-it-checks) · [Exit codes](#exit-codes) · [CI](#run-it-in-ci) · [JSON output](#machine-readable-output) · [Your data](#your-data) · [Contributing](#contributing)

## Install

It is one file. It needs bash 3.2 or newer (the `/bin/bash` that macOS ships
is 3.2), `unzip`, and the Android tools in the table below.

```bash
mkdir -p ~/.local/bin
curl -fsSLo ~/.local/bin/android-16kb-check \
  https://raw.githubusercontent.com/saimskywalker/alignmint/v1.4.0/android-16kb-check
chmod +x ~/.local/bin/android-16kb-check
android-16kb-check path/to/app-release.aab
```

Put `~/.local/bin` on your `PATH`, or download to `/usr/local/bin` with
`sudo` (it is owned by root on macOS and Ubuntu). You can also clone the
repository and run `./android-16kb-check` in place. The repository was called
`android-16kb-check` until October 2026; the script kept that name.

| Tool | Needed for | Where it comes from |
|---|---|---|
| `llvm-objdump` | every run | the NDK: `sdkmanager 'ndk;28.2.13676358'`. GNU `objdump` on `PATH` also works. |
| `zipalign` | APK | SDK build-tools 35 or newer: `sdkmanager 'build-tools;35.0.0'` |
| `bundletool` | AAB | `brew install bundletool`, or [`bundletool-all.jar`](https://github.com/google/bundletool/releases) with `--bundletool` |
| `unzip` | every run | preinstalled on macOS; `apt-get install unzip` on Debian and Ubuntu |

`llvm-objdump` comes from the NDK named by `--ndk`, `ANDROID_NDK_HOME` or
`ANDROID_NDK_ROOT`; otherwise from the highest `ndk/<version>` in the SDK;
otherwise from `PATH`. The SDK is `ANDROID_HOME`, else `ANDROID_SDK_ROOT`,
else `~/Library/Android/sdk` or `~/Android/Sdk` if one exists, and `zipalign`
comes from its `build-tools`, else from `PATH`. A named NDK is final: if it
has no `llvm-objdump`, the run exits `2` instead of using another one.

```bash
android-16kb-check app-release.aab                                  # an app bundle
android-16kb-check app-release.apk                                  # an APK
android-16kb-check --ndk "$ANDROID_HOME/ndk/28.2.13676358" app.aab  # a specific NDK
android-16kb-check --bundletool ~/tools/bundletool-all.jar app.aab  # bundletool as a jar
android-16kb-check --format json app.aab > alignment.json           # JSON on stdout
```

| Option | Effect |
|---|---|
| `--ndk <dir>` | Take `llvm-objdump` from this NDK. An empty value is an error, so `--ndk "$UNSET_VAR"` cannot fall back to auto-detection. |
| `--bundletool <cmd>` | An executable, or a path ending in `.jar`, which is run with `java -jar`. AAB only. Same as `BUNDLETOOL`. |
| `--format text\|json` | `text` is the default. `json` prints one JSON object on stdout and moves the text report to stderr. |
| `-h`, `--help` · `-V`, `--version` | Print and exit `0`. |
| `--` | Ends the options, for a file name that starts with `-`. |

## What it checks

Google Play requires apps that target API 35 or higher to support 16 KB memory
pages on 64-bit devices. From **1 February 2027**, an update that does not
cannot be released
([Android docs](https://developer.android.com/guide/practices/page-sizes#google-play-compatibility-requirement)).
The script does not read `targetSdk`, but since 31 August 2026 phone app
updates have to target API 36
([target API requirement](https://developer.android.com/google/play/requirements/target-sdk)),
so the rule applies to almost every update. Two things have to hold, and they
fail independently:

| Check | How | Passes when |
|---|---|---|
| **Archive alignment** | AAB: `bundletool dump config`. APK: `zipalign -c -P 16 4`. | Uncompressed native libraries are stored at 16 KB boundaries in the zip. The Android Gradle Plugin does this from 8.5.1. |
| **ELF alignment** | `llvm-objdump -p` on every 64-bit `.so` | Every `LOAD` segment is aligned to at least `2**14`. NDK r28 and newer link this way by default. |

Each library and ABI directory gets one line:

| Label | Meaning |
|---|---|
| ![ok](https://img.shields.io/badge/-ok-2da44e) | A 64-bit library whose lowest `LOAD` alignment is `2**14` or more. |
| ![FAIL](https://img.shields.io/badge/-FAIL-d73a4a) | A 64-bit library below `2**14`, or one where objdump found no `LOAD` segment. |
| ![SKIP](https://img.shields.io/badge/-SKIP-lightgrey) | A 32-bit ABI directory such as `armeabi-v7a`. 16 KB pages are a 64-bit feature, so it is exempt, and it is listed so that it is not mistaken for a pass. |
| ![none](https://img.shields.io/badge/-none-bf8700) | A 64-bit ABI directory with no `.so` in it, for example only a `wrap.sh`. |
| ![info](https://img.shields.io/badge/-info-0969da) | The libraries are stored compressed (`useLegacyPackaging = true`). Android extracts them at install, so zip alignment does not apply and the ELF check decides. |

An AAB is read in every module, not only `base`. A library in a feature module
is named by its path in the bundle, such as
`feature_camera/lib/arm64-v8a/libfoo.so`. When a bundle config leaves
`uncompressNativeLibraries` or its `alignment` out, bundletool's default for
the version recorded in the config applies: uncompressed from 0.6.0,
16 KB-aligned from 1.17.0
([`OptimizationsMerger`](https://github.com/google/bundletool/blob/1.18.3/src/main/java/com/android/tools/build/bundletool/optimizations/OptimizationsMerger.java)).

**Reading a failure.** If one of your own libraries fails, build it with NDK
r28 or newer. Most failures are prebuilt `.so` files inside a dependency (an
AAR, a Flutter plugin, a Maven artifact), and your NDK version does not change
those. Find the dependency that ships the named file and upgrade it to a
release built for 16 KB pages, or drop it; this tool cannot relink someone
else's binary. A failure in the archive half is a build setting: upgrade the
Android Gradle Plugin to 8.5.1 or newer.

**What a pass means.** The two properties Play checks hold for what is in the
archive. It does not run the app: a library can be aligned and still assume a
4 KB `PAGE_SIZE` at runtime, so testing on a 16 KB emulator image is still
worth doing. Libraries the app downloads at runtime are not seen.

## Exit codes

| Exit | Verdict | What to do |
|:---:|---|---|
| `0` | ![aligned](https://img.shields.io/badge/-aligned-2da44e) Archive alignment is correct and every 64-bit library is at `2**14` or better. | Upload. |
| `1` | ![unaligned](https://img.shields.io/badge/-unaligned-d73a4a) At least one of the two checks failed. | Fix it; the report names the file. |
| `2` | ![unverified](https://img.shields.io/badge/-could%20not%20verify-bf8700) Nothing was measured, or not all of it. | Read the `CANNOT VERIFY` line on stderr. |

**`2` is not a pass.** A gate that passes when it cannot find its toolchain
is decoration. These all exit `2`:

- a missing `llvm-objdump`, `zipalign`, `bundletool`, `java` for a bundletool
  jar, or `unzip`, or an NDK named by `--ndk` that has no `llvm-objdump`;
- an artifact with no native libraries, with only 32-bit ABIs, or with a
  64-bit ABI directory that holds no `.so`;
- a tool that ran but could not do its check: objdump unable to read a
  library, or a `zipalign` older than build-tools 35, which has no `-P` flag;
- an archive `unzip` could only partly extract, or one that stores a library
  path as a symbolic link;
- a bundle config that relies on bundletool's default but records no
  bundletool version;
- any command failing where the script did not expect it, such as `mktemp`
  with a full or read-only `TMPDIR`.

In a release script, treat `1` as fatal and decide what `2` means to you:

```bash
android-16kb-check "$AAB" || case $? in
  1) echo "unaligned, refusing to release"; exit 1 ;;
  2) echo "WARNING: 16 KB alignment is UNVERIFIED on this machine" ;;
esac
```

## Run it in CI

GitHub's `ubuntu-latest` runner has an NDK, build-tools and a JDK, and sets
`ANDROID_HOME` and `ANDROID_NDK_HOME`. It has no bundletool, so an AAB check
downloads the jar. Add this after the step that builds the release:

```yaml
- name: Check 16 KB page alignment
  run: |
    curl -fsSLo android-16kb-check \
      https://raw.githubusercontent.com/saimskywalker/alignmint/v1.4.0/android-16kb-check
    chmod +x android-16kb-check
    curl -fsSLo bundletool-all.jar \
      https://github.com/google/bundletool/releases/download/1.18.3/bundletool-all-1.18.3.jar
    ./android-16kb-check --bundletool bundletool-all.jar \
      app/build/outputs/bundle/release/app-release.aab
```

For an APK, leave out the bundletool lines and `--bundletool`. Actions runs
`run:` blocks with `bash -e`, so exit `2` fails the step as well; use the
`case` pattern above if you want it as a warning. A GitHub Action that wraps
this is tracked in [#26](https://github.com/saimskywalker/alignmint/issues/26).

## Machine-readable output

`--format json` prints exactly one JSON object on one line of stdout, and
nothing else. The text report goes to stderr. The exit code is the same, and
`exitCode` repeats it. This is the feature-module failure from the tests,
pretty-printed and shortened to two of its four `libraries`:

```json
{
  "schemaVersion": 1,
  "tool": {"name": "alignmint", "version": "1.4.0"},
  "exitCode": 1,
  "summary": {"error": 1, "warning": 0, "info": 0},
  "findings": [
    {"id": "library-unaligned", "severity": "error",
     "message": "feature_camera/lib/arm64-v8a/libcamera.so: LOAD segments aligned to 2**12, below the 2**14 that 16 KB pages need.",
     "path": "test/fixtures/feature-module.aab"}
  ],
  "verdict": "unaligned",
  "reason": "at least one 64-bit library is not 16 KB aligned.",
  "artifact": "test/fixtures/feature-module.aab",
  "kind": "aab",
  "tools": {"objdump": "test/stubs/llvm-objdump", "archive": "bundletool"},
  "archive": {"check": "bundleConfig", "status": "ok",
              "detail": "bundle config declares PAGE_ALIGNMENT_16K"},
  "libraries": [
    {"module": "base", "abi": "arm64-v8a", "name": "libexample.so",
     "path": "base/lib/arm64-v8a/libexample.so", "status": "ok",
     "minAlignLog2": 14, "relro": {"status": "notChecked"}},
    {"module": "feature_camera", "abi": "arm64-v8a", "name": "libcamera.so",
     "path": "feature_camera/lib/arm64-v8a/libcamera.so", "status": "fail",
     "minAlignLog2": 12, "reason": "min align 2**12, below 2**14",
     "relro": {"status": "notChecked"}}
  ],
  "hints": ["A failure is usually a prebuilt .so shipped inside a dependency, built with an older NDK; upgrade or drop the dependency that owns it."]
}
```

The first five keys are the envelope shared with storehound and husk_sdk.
Every exit `2` still prints the object, with `"verdict": "unverified"`; only
`--help`, `--version` and a missing or unknown `--format` value stay text.
[doc/json-output.md](doc/json-output.md) describes every field and lists the
stable finding ids a script can match on.

## Your data

- **Offline.** The script opens no network connection and sends no
  telemetry. Apart from standard Unix commands it runs only `unzip`,
  `llvm-objdump`, `zipalign` and `bundletool` (through `java` for a jar). A
  test fails if code that calls a network tool is added.
- **Writes one temporary directory.** The native libraries are extracted into
  a `mktemp -d` directory, which is removed when the script exits, also after
  an error. The artifact is not modified.
- **Reads the artifact and the toolchain, nothing else.** An archive that
  stores a library path as a symbolic link is refused before anything is
  extracted, so a crafted APK cannot point the check at another file on your
  machine.
- **No user name in reports.** Tool paths under your home directory are
  printed as `~/...`, in the text report and in JSON. The artifact path is
  printed the way you typed it.
- **Names from the artifact cannot steer CI.** A module or library named like
  a GitHub Actions workflow command (`::error::...`) is printed with a
  zero-width space between the two colons, so the runner shows it instead of
  running it. JSON keeps the exact names.

Report a vulnerability privately, as [SECURITY.md](SECURITY.md) describes.

## Contributing

Contributions are welcome, from a sentence in the docs to a new place to find
the toolchain. You do not need an Android SDK to work on the script: the test
suite replaces the tools with stubs and the artifacts with tiny archives.

[![good first issue](https://img.shields.io/github/issues/saimskywalker/alignmint/good%20first%20issue?label=good%20first%20issue&color=7057ff)](https://github.com/saimskywalker/alignmint/issues?q=is%3Aopen+label%3A%22good+first+issue%22+label%3Aaccepted)
[![help wanted](https://img.shields.io/github/issues/saimskywalker/alignmint/help%20wanted?label=help%20wanted&color=008672)](https://github.com/saimskywalker/alignmint/issues?q=is%3Aopen+label%3A%22help+wanted%22+label%3Aaccepted)
[![tests](https://img.shields.io/github/issues/saimskywalker/alignmint/tests?label=tests&color=bfd4f2)](https://github.com/saimskywalker/alignmint/issues?q=is%3Aopen+label%3Atests+label%3Aaccepted)
[![documentation](https://img.shields.io/github/issues/saimskywalker/alignmint/documentation?label=documentation&color=0075ca)](https://github.com/saimskywalker/alignmint/issues?q=is%3Aopen+label%3Adocumentation+label%3Aaccepted)

### Pick something

| Label | What it means |
|---|---|
| `good first issue` | Small and self-contained. The issue names the lines to change and says how to test it. |
| `help wanted` | Bigger, or needs some Android build background. Ask in the issue if anything is unclear. |
| `tests` | Test suite, stubs and fixtures. Only `test/run.sh` changes. |
| `documentation` | README and docs. No shell needed for most of them. |
| `accepted` | Ready to work on. A pull request must close an issue with this label. |

Comment on the issue before you start, so two people do not do the same work.
A useful report without an issue to pick: a real APK or AAB where this tool
and Play Console disagree. Say which way round, and the AGP, NDK and
bundletool versions.

### Make the change

```bash
git clone https://github.com/<you>/alignmint && cd alignmint
test/run.sh                                        # the whole suite, no SDK needed
test/run.sh golden                                 # only tests whose name contains "golden"
shellcheck android-16kb-check test/run.sh test/stubs/*
```

### What a pull request needs

The `PR rules` check enforces these:

- **`Closes #N`** pointing at an `accepted` issue, one issue per pull request.
- **A test** under `test/` for every change to `android-16kb-check`. A bug fix
  comes with a test that fails without it.
- **At most 400 changed lines**, and no new `# shellcheck disable` line or
  `.shellcheckrc`.
- **At most 2 open pull requests** per person.

Also: no new path may reach exit `0` without reading the artifact, and the
text report must not change unless the change is meant to (`test/golden/`
pins it byte for byte). Using AI is fine; say which tool and model in the
template's "AI use" section, write the description yourself, and make sure you
understand every line.
[CONTRIBUTING.md](CONTRIBUTING.md) explains the exit-code rules and the test
harness, and [AGENTS.md](AGENTS.md) is the brief to give a coding agent.

### What you can expect

A reply on new issues and pull requests within 3 days, and a review within 7
days of the checks going green. If that slips, a comment pinging the
maintainer is welcome.

Questions and "does this work with my setup" go to
[Discussions](https://github.com/saimskywalker/alignmint/discussions). Please
follow the [code of conduct](CODE_OF_CONDUCT.md).

## Trademarks

Google Play and Android are trademarks of Google LLC. This project is
independent and is not affiliated with, sponsored by or endorsed by Google.

## License

MIT. See [LICENSE](LICENSE).
