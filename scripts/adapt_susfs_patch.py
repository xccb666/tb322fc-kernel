#!/usr/bin/env python3
"""按目标内核树修正 SUSFS 补丁的上下文行。

背景
----
SUSFS 补丁固定在 simonpunk/susfs4ksu @ f98f08223bbf，是对着较新的
android15-6.6 树生成的。老版本内核（实测 6.6.89）个别文件的 include 块
比补丁基线少一行，导致 hunk 的上下文匹配不上，`patch --dry-run` 判死。

做法
----
只处理**上下文行**（补丁里以单个空格开头的行）：如果目标文件里根本没有
这一行，就把它从 hunk 中剔除，并同步扣减 hunk 头的行数计数。
`+` / `-` 行一律不动，所以补丁语义不变。

剔除是幂等的：第二次运行不会再改动任何东西。

用法
----
    adapt_susfs_patch.py <patch_file> <kernel_tree_root>
"""

import os
import re
import sys

HUNK_RE = re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)$')


def read_lines(path):
    with open(path, 'r', encoding='utf-8', errors='replace', newline='') as f:
        return f.read().split('\n')


def is_boundary(line):
    return line.startswith('@@') or line.startswith('diff --git')


def main():
    if len(sys.argv) != 3:
        sys.stderr.write('usage: adapt_susfs_patch.py <patch_file> <kernel_tree_root>\n')
        return 2

    patch_path, tree = sys.argv[1], sys.argv[2]
    lines = read_lines(patch_path)

    out = []
    cur_file = None
    file_cache = {}
    dropped = 0
    i = 0

    while i < len(lines):
        line = lines[i]

        if line.startswith('diff --git'):
            cur_file = line.split(' b/')[-1].strip()

        m = HUNK_RE.match(line)
        if not m or not cur_file:
            out.append(line)
            i += 1
            continue

        old_start, old_cnt = int(m.group(1)), int(m.group(2) or 1)
        new_start, new_cnt = int(m.group(3)), int(m.group(4) or 1)
        tail = m.group(5)

        body = []
        i += 1
        while i < len(lines) and not is_boundary(lines[i]):
            body.append(lines[i])
            i += 1

        target = os.path.join(tree, cur_file)
        if cur_file not in file_cache:
            if os.path.isfile(target):
                file_cache[cur_file] = set(
                    l.strip() for l in read_lines(target)
                )
            else:
                file_cache[cur_file] = None
        known = file_cache[cur_file]

        kept = []
        if known is not None:
            for bl in body:
                if bl.startswith(' ') and bl[1:].strip() and bl[1:].strip() not in known:
                    # 目标树里没有这一行 —— 上下文不成立，剔除
                    sys.stdout.write(
                        'adapt: %s 剔除不存在的上下文行: %s\n' % (cur_file, bl[1:].strip())
                    )
                    old_cnt -= 1
                    new_cnt -= 1
                    dropped += 1
                    continue
                kept.append(bl)
        else:
            kept = body

        out.append('@@ -%d,%d +%d,%d @@%s' % (old_start, old_cnt, new_start, new_cnt, tail))
        out.extend(kept)

    if dropped:
        with open(patch_path, 'w', encoding='utf-8', newline='') as f:
            f.write('\n'.join(out))
        sys.stdout.write('adapt: 共剔除 %d 行上下文，补丁已就地修正\n' % dropped)
    else:
        sys.stdout.write('adapt: 补丁上下文与目标树一致，无需修改\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
