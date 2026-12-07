# Test fixtures

These are tiny ZIP archives that mimic the *layout* of an APK and an AAB. The
`.so` entries are not real ELF files — the tests stub `llvm-objdump`, so what
matters here is only where the entries sit inside the archive.

| file | contains |
|---|---|
| `sample.apk` | `lib/arm64-v8a/` (two libs) and `lib/armeabi-v7a/` (one lib) |
| `sample.aab` | the same, nested under `base/lib/` as an AAB stores it |
| `feature-module.aab` | `base/lib/` plus a `feature_camera/lib/` module with its own 64-bit and 32-bit libs, a module with no `lib/`, and decoys that are not libraries to measure: a `.so` under `base/assets/lib/` and debug symbols under `BUNDLE-METADATA/` |
| `feature-only-libs.aab` | no `base/lib/`; the only 64-bit lib is in `feature_ml/lib/arm64-v8a/` |
| `no-native-libs.apk` | no `lib/` directory at all |
| `only-32bit.apk` | `lib/armeabi-v7a/` only, no 64-bit ABI |
| `empty-64bit-abi.apk` | `lib/arm64-v8a/` holding only a `wrap.sh`, so there is a 64-bit ABI directory but no 64-bit library to measure |
| `escape-names.apk` | a 64-bit lib named `lib"quote\back.so`, so `--format json` has to escape a quote and a backslash |
| `compressed-libs.apk` | `lib/arm64-v8a/` and `lib/armeabi-v7a/` with every entry deflated, as `useLegacyPackaging = true` packages them |
| `unreadable-entry.apk` | two 64-bit `.so`, one of them stored with a compression method `unzip` cannot decode, so extraction is necessarily partial |
| `symlink-lib.apk` | `lib/arm64-v8a/libexample.so` stored as a Unix symbolic link to `../../../../../../../../../../bin/sh`, plus a 32-bit lib |
| `workflow-command-names.apk` | a 64-bit lib named `::warning::forged.so` and a 32-bit ABI directory named `::error title=forged::32-bit`, names GitHub Actions would run as workflow commands at the start of a line |
| `workflow-command-module.aab` | `base/lib/` plus a module named `::notice::forged` with its own 64-bit lib |

Committed as binaries so the suite needs no zip tool. Regenerate with
`make-fixtures.py` if the layout ever has to change.
