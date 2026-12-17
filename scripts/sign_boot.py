#!/usr/bin/env python3
"""用 AOSP testkey 给 boot.img 重签。

用法:
    sign_boot.py <skeleton.img> <Image> <out.img> <avbtool.py> <key.pem>

骨架必须是带 AVB footer 的完整分区镜像（如设备 dump 的 boot_a.img）。
所有签名参数（partition_size / algorithm / rollback_index / salt / props）
都从骨架的 footer 继承，只替换内核。
"""
import os
import re
import struct
import subprocess
import sys


def avb_info(avbtool, image):
    r = subprocess.run([sys.executable, avbtool, "info_image", "--image", image],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"[FAIL] avbtool info_image: {r.stderr.strip()}")
    return r.stdout


def grab(text, pattern, default=None):
    m = re.search(pattern, text)
    return m.group(1) if m else default


def main():
    if len(sys.argv) != 6:
        raise SystemExit(__doc__)
    skeleton, image, out, avbtool, key = sys.argv[1:6]

    for p in (skeleton, image, avbtool, key):
        if not os.path.exists(p):
            raise SystemExit(f"[FAIL] 缺少文件: {p}")

    info = avb_info(avbtool, skeleton)
    part_size = grab(info, r"Image size:\s+(\d+) bytes")
    algorithm = grab(info, r"Algorithm:\s+(\S+)")
    rollback = grab(info, r"Rollback Index:\s+(\d+)", "0")
    salt = grab(info, r"Salt:\s+([0-9a-fA-F]+)")
    props = re.findall(r"Prop:\s+(\S+)\s+->\s+'([^']*)'", info)

    if not part_size or not algorithm or algorithm == "NONE":
        raise SystemExit("[FAIL] 骨架缺少有效 AVB footer，无法继承签名参数")

    sk = open(skeleton, "rb").read()
    kern = open(image, "rb").read()
    if sk[:8] != b"ANDROID!":
        raise SystemExit("[FAIL] 骨架不是 Android boot 镜像")

    hdr = bytearray(sk[:4096])
    old_k = struct.unpack("<I", hdr[8:12])[0]
    struct.pack_into("<I", hdr, 8, len(kern))

    img = bytes(hdr) + kern
    img += b"\x00" * ((-len(img)) % 4096)
    open(out, "wb").write(img)

    print(f"[INFO] kernel: {old_k} -> {len(kern)}  bytes")
    print(f"[INFO] image : {len(img)}  (partition {part_size})")
    print(f"[INFO] alg={algorithm} rollback={rollback} salt={salt[:16] if salt else '-'}...")
    print(f"[INFO] props: {props}")

    cmd = [sys.executable, avbtool, "add_hash_footer",
           "--image", out,
           "--partition_size", str(part_size),
           "--partition_name", "boot",
           "--algorithm", algorithm,
           "--key", key,
           "--rollback_index", str(rollback)]
    if salt:
        cmd += ["--salt", salt]
    for k, v in props:
        cmd += ["--prop", f"{k}:{v}"]

    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"[FAIL] add_hash_footer: {r.stderr.strip()}")

    # 复核 digest
    import hashlib
    d = open(out, "rb").read()
    orig = len(img)
    if salt:
        calc = hashlib.sha256(bytes.fromhex(salt) + d[:orig]).hexdigest()
        expect = grab(avb_info(avbtool, out), r"Digest:\s+([0-9a-f]+)")
        ok = calc == expect
        print(f"[CHECK] digest {'MATCH' if ok else 'MISMATCH'} ({calc[:16]}...)")
        if not ok:
            raise SystemExit("[FAIL] digest 校验失败")

    print(f"[OK] signed: {out}  size={os.path.getsize(out)}")


if __name__ == "__main__":
    main()
