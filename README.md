# TB322FC 6.6.139 · SukiSU-Nova built-in

面向 **Lenovo Legion Y700 四代 (TB322FC) / ZUXOS 2.5.10.038 / Android 17 / 6.6.139** 的 GitHub Actions 内核编译包。

## 包含什么

- **SukiSU-Nova builtin-new**（commit `5a3ec4145059ed2c4f22c70a16a28a616e104c33`）
  - `CONFIG_KSU=y`，编译进内核（不是 LKM）
  - `CONFIG_KPM=y`
  - `CONFIG_KSU_SUSFS=y` 及全套 SUSFS 子开关（inline hook）
- **SUSFS v2.4.0**，`gki-android15-6.6`（commit `d7351e7bafb92a4e4ada170c96311ddb7a9b1815`）
- **NoMount v2.3.1**（commit `dcd77d03e9912f397a586d7da81694d1628f170e`，`CONFIG_NOMOUNT=y`）
- **CVE-2026-43499 修复**：cherry-pick 6.6.140 的 `8a1fc8d698ac5e5916e3082a0f74450d71f9611f`
  （`kernel/locking/rtmutex.c`，`remove_waiter()` 的 waiter::task UAF）
- 目标内核 release：`6.6.139-android15-8-g5d4cdf2ffe45-ab16023396-4k`
- 目标构建时间：`Wed Aug  5 22:41:46 UTC 2026`

SukiSU-Nova、SUSFS、NoMount 的源码都已放在 `vendor/`，Actions 不需要再去 clone 它们。
只有 6.6.139 内核源码和 LLVM 工具链由 workflow 下载。

## 怎么用

1. 在 GitHub 新建一个空仓库，把本目录（含 `.github/workflows/build.yml`）上传进去。
2. （推荐）把 **你当前 2.5.10.038 固件的完整原厂 `boot.img`** 放到 `input/boot.img`。
   不放也行：workflow 会退回使用内置的 `input/boot-header-6.6.139.bin`（4096 字节 v4 header）
   来拼未签名 boot。这个兜底 header 是从 6.6.139 的 boot 里取的，未与你的 2.5.10.038 原厂 boot 逐字段核对过；
   有条件还是放自己的原厂 `boot.img`。
3. 进仓库 **Actions → Build TB322FC 6.6.139 SukiSU-Nova → Run workflow**。
4. 等完成，下载 Artifacts：
   - `TB322FC-6.6.139-SukiSU-Nova-Image`：`Image`、`.config`、`boot-unsigned.img`
   - `TB322FC-6.6.139-SukiSU-Nova-unsigned-boot`：单独的未签名 `boot-unsigned.img`

## 行为说明

- `boot-unsigned.img` 是 **raw boot 镜像**，用 `input/boot.img` 的 4096 字节 header + 新 Image 组成
  （没放 `input/boot.img` 时改用内置的 `input/boot-header-6.6.139.bin`），
  **没有 AVB footer**。脚本要求原镜像 `ramdisk_size == 0`（TB322FC 的 GKI boot 符合，ramdisk 在 init_boot）。
- workflow **不签名**。签名请在本地做。仓库带了参考签名脚本与 AOSP testkey：

  ```bash
  python3 scripts/sign_boot.py input/boot.img \
      kernel_workspace/common/out/arch/arm64/boot/Image \
      boot-signed.img scripts/avb/avbtool.py scripts/avb/testkey_rsa4096.pem
  ```

  它会从原 boot 的 AVB footer 继承 partition_size / algorithm / rollback_index / salt / props。
  用之前先确认你这版 2.5.10.038 的 AVB 公钥链仍然认可 AOSP testkey；不认可就不能只签 boot。
- 第一次没有 ccache 会慢一些。失败时把 Actions 报错行截出来；多半会停在某个补丁或配置处。
- 锁 BL 的刷入不在这个仓库的范围里。需要签名 boot 后自己走对应刷写流程。

## 来源

- 6.6.139 构建骨架、原厂 boot 拼接与签名脚本基于 qingjiu1337/Build_Lenovo_sm8750-y700-4
- SukiSU-Nova: `SukiSU-Nova/SukiSU-Nova` `builtin-new` 分支
- SUSFS: `simonpunk/susfs4ksu` `gki-android15-6.6` 分支
- NoMount: `maxsteeel/nomount` v2.3.1
- CVE-2026-43499 fix: Linux 6.6.140 stable commit `8a1fc8d698ac5e5916e3082a0f74450d71f9611f`
