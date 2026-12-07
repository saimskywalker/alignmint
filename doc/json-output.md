# `--format json`

`android-16kb-check --format json` prints one JSON object on a single line of
stdout, followed by a newline, and nothing else. The text report goes to
stderr; add `2>/dev/null` to drop it. The exit code is the same `0`, `1` or
`2` as in text mode. The README has
[an example](../README.md#machine-readable-output).

Every run that exits `2`, including an unknown option, a missing artifact and
a missing toolchain, still prints the object, with `"verdict": "unverified"`.
Three things stay text: `--help`, `--version`, and a missing or unknown
`--format` value, since there is then no agreed format to answer in.

The `--format json` tests in `test/run.sh` check that stdout holds exactly
one object, and where `python3` is installed they also run
`test/check-json.py`, which checks the envelope.

## Fields

| field | meaning |
|---|---|
| `schemaVersion` | `1`. Raised only when a field is removed, renamed or changes meaning; new fields can appear without it changing, so ignore keys you do not know. |
| `tool` | `{"name": "alignmint", "version": ...}`, the version of the script that wrote it. |
| `exitCode` | The process exit code: 0, 1 or 2. |
| `summary` | `{"error", "warning", "info"}`: how many findings have each severity. |
| `findings` | One entry per problem found, each with `id` (stable, see below), `severity` (`error`, `warning` or `info`), `message`, and `path`, the artifact, once one was named. Empty when aligned with nothing to report. |
| `verdict` | `"aligned"` (exit 0), `"unaligned"` (exit 1) or `"unverified"` (exit 2). |
| `reason` | Why the verdict is not `aligned`: the `FAIL —` or `CANNOT VERIFY —` line of the text report. `null` when aligned. |
| `artifact` | The path as given on the command line, or `null` if the run stopped before one was known. |
| `kind` | `"apk"`, `"aab"`, or `null` if the run stopped before that was known. |
| `tools` | `objdump` and `archive` (bundletool for an AAB, zipalign for an APK), as the text report's header names them: a path under the home directory starts with `~/`. `null` for one that was not resolved. |
| `archive` | The archive-alignment check: `check` is `"bundleConfig"`, `"zipalign"`, or `"centralDirectory"` for an APK whose libraries are all compressed; `status` is `"ok"` or `"fail"`, `detail` is the text report's line. `null` if the run stopped before the check gave an answer. |
| `libraries` | One entry per line of the ELF section of the text report, in the same order. Empty if the run stopped before it. |
| `hints` | What to do next, as a list of strings; empty when aligned. Each string is one whole sentence or paragraph: for `unverified` these are the lines the text report prints under `CANNOT VERIFY`, with the lines it wraps for the terminal joined back together. |

Each entry in `libraries` is either a 64-bit library (`ok` or `fail`) or a
whole ABI directory (`skip` or `none`). Keys that do not apply are left out.

| field | meaning |
|---|---|
| `module` | The AAB module (`"base"`, `"feature_camera"`, ...). `null` for an APK. |
| `abi` | `"arm64-v8a"`, `"armeabi-v7a"`, ... |
| `name` | Libraries only: the file name. |
| `path` | Path inside the archive: the library, or the ABI directory. |
| `status` | `"ok"`, `"fail"`, `"skip"` (32-bit, exempt) or `"none"` (a 64-bit ABI directory holding no `.so`), matching `[ok]`, `[FAIL]`, `[SKIP]` and `[none]` in the text report. |
| `minAlignLog2` | Libraries only: the lowest LOAD segment alignment as a power of two (`14` is 16 KB), or `null` when no LOAD segment could be read. |
| `reason` | Why it is not `ok`. Left out for `ok`. |
| `relro` | Libraries only: `{"status": "notChecked"}`. This script does not check GNU_RELRO yet; the field is there so that a later check can fill it in without changing the shape. |
| `libraryCount` | `skip` and `none` only: how many `.so` files the directory holds. |

## Finding ids

The ids are stable: a script can match on them, and they will not be renamed
without a new `schemaVersion`. A 32-bit ABI directory is not a finding; it is
reported in `libraries` with status `skip`.

| id | severity | verdict | when |
|---|---|---|---|
| `library-unaligned` | error | unaligned | A 64-bit library has a LOAD segment aligned below `2**14`. One finding per library; the message names it. |
| `library-no-load` | error | unaligned | objdump read a 64-bit library but found no readable LOAD segment in it. |
| `archive-unaligned` | error | unaligned | The bundle config stores native libraries uncompressed without `PAGE_ALIGNMENT_16K`, or zipalign reports the APK is not 16 KB aligned. |
| `archive-compressed` | info | any | Native libraries are stored compressed, so zip alignment does not apply. |
| `abi-without-libraries` | warning | any | A 64-bit ABI directory holds no `.so` (the `[none]` line). If no other 64-bit library was read either, `nothing-measured` follows. |
| `option-invalid` | error | unverified | An unknown option, an option missing its value, or more than one artifact. |
| `artifact-missing` | error | unverified | No artifact was given, or the path does not exist. |
| `artifact-invalid` | error | unverified | The path is not a regular file, or does not end in `.apk` or `.aab`. |
| `tool-missing` | error | unverified | A required tool was not found: llvm-objdump (including under the NDK named by `--ndk` or `ANDROID_NDK_HOME`), bundletool, java for a bundletool `.jar`, zipalign or unzip. |
| `tool-failed` | error | unverified | A tool was found but could not do its check: zipalign exited with something other than 0 or 1, or objdump could not read a library. |
| `bundle-config-unversioned` | error | unverified | The bundle config leaves native library packaging to bundletool's default but records no bundletool version. |
| `archive-unreadable` | error | unverified | bundletool could not read the bundle config, or unzip could not list or fully extract the native libraries. |
| `archive-symlink` | error | unverified | The archive stores a native library path as a symbolic link, so nothing was extracted. Added in 1.4.0. |
| `no-native-libraries` | error | unverified | The artifact has no native libraries at all. |
| `32-bit-only` | error | unverified | The artifact has only 32-bit ABIs, so there is nothing to check. |
| `nothing-measured` | error | unverified | There is a 64-bit ABI directory, but no 64-bit library was read. |
| `unexpected-failure` | error | unverified | A command failed where the script did not expect it, for example `mktemp` with a full `TMPDIR`. The message names the command. Added in 1.4.0. |
