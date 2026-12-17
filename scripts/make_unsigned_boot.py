#!/usr/bin/env python3
"""把新编译的 Image 装进原厂 boot.img 的 header，产出未签名的 boot（不打 AVB footer）。

用法:
    make_unsigned_boot.py <stock_boot.img> <Image> <out.img>

stock_boot.img 建议用与你手机固件完全一致的原厂 boot.img（完整 96MB 镜像）。
脚本只取它的前 4096 字节 boot header，并把 header.kernel_size 更新为新 Image 的大小。
要求原镜像的 ramdisk_size == 0（TB322FC 的 GKI boot 是 v4 + 无 ramdisk，ramdisk 在 init_boot）。
"""
import hashlib
import os
import struct
import sys

MAGIC = b"ANDROID!"


def fail(msg: str) -> None:
    print(f"[FAIL] {msg}", file=sys.stderr)
    raise SystemExit(1)


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__)
        return 2

    skeleton, image, out = sys.argv[1:4]
    for p in (skeleton, image):
        if not os.path.isfile(p):
            fail(f"missing file: {p}")

    sk = open(skeleton, "rb").read()
    kern = open(image, "rb").read()

    if len(sk) < 4096 or sk[:8] != MAGIC:
        fail("skeleton does not look like an Android boot image")

    hdr = bytearray(sk[:4096])
    (header_version,) = struct.unpack_from("<I", hdr, 40)
    (old_kernel_size,) = struct.unpack_from("<I", hdr, 8)
    (ramdisk_size,) = struct.unpack_from("<I", hdr, 12)

    if header_version not in (3, 4):
        fail(f"unexpected boot header version {header_version}; expected v3/v4")
    if ramdisk_size != 0:
        fail(
            f"ramdisk_size is {ramdisk_size}, not 0; refusing to drop a boot ramdisk. "
            "This script only handles the TB322FC GKI boot layout (ramdisk in init_boot)."
        )

    struct.pack_into("<I", hdr, 8, len(kern))
    img = bytes(hdr) + kern
    pad = (-len(img)) % 4096
    img += b"\x00" * pad

    if len(sk) > 4096 and len(img) > len(sk):
        fail(
            f"new boot payload ({len(img)} bytes) is larger than skeleton ({len(sk)} bytes); "
            "use the real partition-sized stock boot.img or check the Image"
        )

    with open(out, "wb") as f:
        f.write(img)

    h = hashlib.sha256(img).hexdigest()
    print(f"[OK] header v{header_version}, kernel {old_kernel_size} -> {len(kern)} bytes")
    print(f"[OK] unsigned boot: {out} ({len(img)} bytes, padding {pad} bytes, sha256 {h})")
    if len(sk) == 4096:
        print("[INFO] header-only skeleton: the output is NOT checked against the partition size.")
    print("[INFO] no AVB footer was added; sign it before flashing to an AVB-enforcing device.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
