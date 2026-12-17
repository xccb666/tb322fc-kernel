# AVB 签名工具（vendor）

这两个文件是从外部取来后直接放进仓库的，目的是让签名链路不依赖任何第三方仓库的可用性。

| 文件 | 来源 | 许可 |
|---|---|---|
| `avbtool.py` | AOSP `external/avb/avbtool.py`，本次经 `showdo/AOSP-Testkey-BootSigner` 取得 | MIT，文件头的原始版权声明保留未动 |
| `testkey_rsa4096.pem` | AOSP 公开测试密钥（`build/make/target/product/security/testkey_rsa4096.pem`） | 公开密钥，不是机密 |

## 为什么用这把密钥

公钥 sha1 = `2597c218aae470a130f61162feaae70afd97f011`。

联想 Y700 这批设备的 AVB 链就是用 AOSP testkey 签的，`vbmeta` 里 `boot` 是 Chain Partition
描述符（只校验公钥、不校验内容），所以用同一把密钥重签的 `boot.img` 不需要解锁 BL 就能刷入。

## 谁在用

`scripts/sign_boot.py` 通过命令行参数接收这两个路径，签名参数（partition_size / algorithm /
rollback_index / salt / props）全部从骨架的 AVB footer 继承，只替换内核。

骨架本身托管在本仓库 Release，见主 README 的「骨架来源」一节。

## 升级 avbtool

从 AOSP 拉同名文件覆盖即可，然后跑一次确认能解析现有骨架：

```bash
python3 scripts/avb/avbtool.py info_image --image boot.img | head -8
```

如果 AOSP 改了输出格式，`sign_boot.py` 里的正则（`Image size` / `Algorithm` /
`Rollback Index` / `Salt` / `Prop:`）需要同步调整。
