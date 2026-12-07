#!/usr/bin/env python3
"""Regenerate the archive fixtures. Run from this directory: python3 make-fixtures.py

The .so payloads are deliberately not valid ELF. The tests stub llvm-objdump,
so the only thing these fixtures need to get right is the archive layout.
"""
import struct
import zipfile

SO = b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 56 + b"not-a-real-elf-body-fixture-only\n"


def make(path, entries, method=zipfile.ZIP_STORED):
    with zipfile.ZipFile(path, "w", method) as z:
        for name, data in entries:
            z.writestr(name, data)


make("sample.apk", [
    ("AndroidManifest.xml", b"fixture\n"),
    ("lib/arm64-v8a/libexample.so", SO),
    ("lib/arm64-v8a/libsecond.so", SO),
    ("lib/armeabi-v7a/liblegacy.so", SO),
])
make("sample.aab", [
    ("BundleConfig.pb", b"fixture\n"),
    ("base/lib/arm64-v8a/libexample.so", SO),
    ("base/lib/armeabi-v7a/liblegacy.so", SO),
])
# An AAB with a dynamic feature module that carries its own native code next
# to base's. The other entries are decoys that must NOT be measured: a .so
# shipped as an asset (lib/ is in its path, but not as <module>/lib/), the
# debug-symbol files bundletool keeps under BUNDLE-METADATA/, and a module
# with no native code at all.
make("feature-module.aab", [
    ("BundleConfig.pb", b"fixture\n"),
    ("BUNDLE-METADATA/com.android.tools.build.debugsymbols/arm64-v8a/libcamera.so.sym", b"fixture\n"),
    ("base/manifest/AndroidManifest.xml", b"fixture\n"),
    ("base/lib/arm64-v8a/libexample.so", SO),
    ("base/lib/armeabi-v7a/liblegacy.so", SO),
    ("base/assets/lib/arm64-v8a/libasset_decoy.so", SO),
    ("feature_camera/manifest/AndroidManifest.xml", b"fixture\n"),
    ("feature_camera/lib/arm64-v8a/libcamera.so", SO),
    ("feature_camera/lib/armeabi-v7a/libcamera.so", SO),
    ("feature_nolibs/manifest/AndroidManifest.xml", b"fixture\n"),
])
# An AAB whose only native code is in a feature module; base has no lib/.
make("feature-only-libs.aab", [
    ("BundleConfig.pb", b"fixture\n"),
    ("base/manifest/AndroidManifest.xml", b"fixture\n"),
    ("feature_ml/manifest/AndroidManifest.xml", b"fixture\n"),
    ("feature_ml/lib/arm64-v8a/libmlkit_prebuilt.so", SO),
])
make("no-native-libs.apk", [
    ("AndroidManifest.xml", b"fixture\n"),
])
make("only-32bit.apk", [
    ("AndroidManifest.xml", b"fixture\n"),
    ("lib/armeabi-v7a/liblegacy.so", SO),
])
# A 64-bit ABI directory that holds no .so. wrap.sh is a real file Android
# looks for at lib/<abi>/wrap.sh, so this shape is not hypothetical. There is
# no 64-bit library here to measure, which makes it a 2 and not a pass.
make("empty-64bit-abi.apk", [
    ("AndroidManifest.xml", b"fixture\n"),
    ("lib/arm64-v8a/wrap.sh", b"#!/system/bin/sh\nexec \"$@\"\n"),
    ("lib/armeabi-v7a/liblegacy.so", SO),
])
# Library names that JSON has to escape: a double quote and a backslash. Both
# are legal in a zip entry name and survive extraction on macOS and Linux, so
# --format json must still print a valid object for them.
make("escape-names.apk", [
    ("AndroidManifest.xml", b"fixture\n"),
    ("lib/arm64-v8a/lib\"quote\\back.so", SO),
    ("lib/armeabi-v7a/liblegacy.so", SO),
])
# Every lib/ entry deflated, as AGP packages an APK with useLegacyPackaging.
make("compressed-libs.apk", [
    ("AndroidManifest.xml", b"fixture\n"),
    ("lib/arm64-v8a/libexample.so", SO),
    ("lib/armeabi-v7a/liblegacy.so", SO),
], zipfile.ZIP_DEFLATED)

# An archive holding a 64-bit .so that unzip will refuse to extract: its
# compression method is patched to one Info-ZIP does not implement, which is
# how a partial extraction is produced without depending on a corrupt file.
# The point is only that unzip skips an entry and says so in its exit status;
# a full disk or a truncated archive produce the same shape. One 64-bit
# library is readable and one is not, so a run that ignores unzip's status
# measures half the artifact and calls it a pass.
make("unreadable-entry.apk", [
    ("AndroidManifest.xml", b"fixture\n"),
    ("lib/arm64-v8a/libgood.so", SO),
    ("lib/arm64-v8a/libopaque.so", SO),
])

def patch_method(path, entry, method=14):
    """Rewrite one entry's compression method, in both headers that carry it."""
    data = bytearray(open(path, "rb").read())
    for magic, name_off, method_off in ((b"PK\x03\x04", 26, 8), (b"PK\x01\x02", 28, 10)):
        i = 0
        while True:
            i = data.find(magic, i)
            if i < 0:
                break
            nlen = struct.unpack_from("<H", data, i + name_off)[0]
            start = i + (30 if magic == b"PK\x03\x04" else 46)
            if data[start:start + nlen] == entry:
                struct.pack_into("<H", data, i + method_off, method)
            i += 4
    open(path, "wb").write(bytes(data))

patch_method("unreadable-entry.apk", b"lib/arm64-v8a/libopaque.so")


def make_with_link(path, entries, link, target):
    """As make(), plus one entry stored as a Unix symbolic link to target."""
    make(path, entries)
    info = zipfile.ZipInfo(link, date_time=(2026, 12, 1, 0, 0, 0))
    info.create_system = 3  # Unix, so unzip reads the mode bits below
    info.external_attr = 0o120777 << 16  # S_IFLNK | 0777
    with zipfile.ZipFile(path, "a") as z:
        z.writestr(info, target)

# A 64-bit .so stored as a symbolic link that leaves the archive. Info-ZIP
# unzip on Linux recreates it, so objdump would read /bin/sh on the machine
# running the check instead of a library from the artifact.
make_with_link("symlink-lib.apk", [
    ("AndroidManifest.xml", b"fixture\n"),
    ("lib/armeabi-v7a/liblegacy.so", SO),
], "lib/arm64-v8a/libexample.so", "../../../../../../../../../../bin/sh")
# Module and ABI directory names that GitHub Actions would run as workflow
# commands if a line of the text report started with them.
make("workflow-command-names.apk", [
    ("AndroidManifest.xml", b"fixture\n"),
    ("lib/arm64-v8a/::warning::forged.so", SO),
    ("lib/::error title=forged::32-bit/liblegacy.so", SO),
])
make("workflow-command-module.aab", [
    ("BundleConfig.pb", b"fixture\n"),
    ("base/lib/arm64-v8a/libexample.so", SO),
    ("::notice::forged/lib/arm64-v8a/libfeature.so", SO),
])
