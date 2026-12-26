# 构建、检查和恢复

[主页](../README.md) · [English](tools.en.md) · [示例](../examples/README.md)

所有命令从 SDK 根目录运行。使用 Python 3.11 或更新版本，`py -3` 可替换 `python3`。SDK 使用 Python 标准库。生成的项目自带构建助手，构建时无需联网、游戏或其他项目源码。

## 离线检查

~~~powershell
python3 -B -X utf8 build.py
python3 -B -X utf8 examples/build_all.py ../Demos
python3 -B -X utf8 dependencies.py ../Demos/mods
python3 -B -X utf8 diagnose.py --offline --package SiRanLib.zip --package ../Demos/mods/wayfarer_1.0.0.zip --output ../OfflineCheck
~~~

- `build.py` 构建共享前置。项目内的同名脚本构建自己的 Mod，可传 `--out-dir`。生成包带十种语言对象，脚本通过编码还原检查才替换同名文件。
- `dependencies.py` 接受目录或若干 ZIP，核对前置、版本、必需接口、重复声明及外部物品。无声明的独立 Mod 不计入清单数量。离线检查无法读取游戏中的 Mod 开关。
- `diagnose.py --offline` 还检查脚本编号、脚本键、物品键、Buff 键和语言文件。每个 `--package` 指定一个 ZIP，输出必须选新目录。`diagnosis.json` 中 `issues` 是发现的问题，`runs` 为空表示没有启动游戏。

## 在正式版副本里核对

Windows 上先通过 Steam 正常启动游戏一次并退出，以生成配置文件。下面的指令会运行选中的 Mod，请使用可信来源的 ZIP。检查器自动寻找 Steam 游戏库。找不到时，加 `--game-dir "你的 Steam 库/steamapps/common/Tinkerlands"` 或设置 `TINKERLANDS_DIR`。默认临时副本放在报告目录下，可用 `--scratch-dir` 指定空间足够的工作目录。报告和副本均放在游戏及存档目录之外。

~~~powershell
python3 -B -X utf8 diagnose.py --package SiRanLib.zip --package ../Demos/mods/wayfarer_1.0.0.zip --output ../GearCheck --show
python3 -B -X utf8 equipment_native.py ../GearCheck/diagnosis.json --out ../GearCheck/equipment-layout.json
~~~

第一行使用后台桌面的独立副本，在标题界面检查加载、直接引用资源、数据库字段和前置声明。工具复制游戏文件和选项，重定向临时用户目录，结束后清理副本。不会进入世界。第二行从完整报告导出待核对的新装备表。若已有原版编号变化，复核适配和表后同步、重新构建受影响 Mod。只替换前置无法改变已写入内容 ZIP 的数据。

查看 `summary.txt` 中文摘要或 `diagnosis.json`。`runs[].loaded` 和 `complete` 记录实际加载和探针完成情况，`absent` 列出找不到的直接引用，`equipment.changed` 列出与 SDK 的差异。缺少可选资源或字段变化时也要查看这些列表。启动通过不能证明玩法或老存档兼容。

省略 `--package` 时检查已安装组合。默认报告在 `verification/check-日期-时间`，自动选取上次合格的全量报告。可通过 `--baseline 报告目录` 指定对照，`--without 文件名.zip` 临时从副本排除一个安装包。优先核对 `comparison.alerts` 中的建筑编号。`compare.py 前目录 后目录` 只比较同构建、同场景的性能记录，内存为整个进程的用量。

## 备份与恢复

退出游戏后手动运行。默认读取 Windows 当前用户的 Tinkerlands 目录，也可在 `create` 后用 `--source` 指定自己的副本。将第二行的路径换成第一行实际输出的文件。

~~~powershell
python3 -B -X utf8 backup.py create
python3 -B -X utf8 backup.py verify backups/Tinkerlands-YYYYMMDD-HHMMSS-ffffff.zip
python3 -B -X utf8 backup.py restore --out ../Recovered
~~~

备份包含角色、世界和选定设置，按文件校验。`restore` 默认读取最近一份默认目录下的备份，也可传指定 ZIP。只向新文件夹恢复，日常存档不会被替换。重新使用前核对版本和 Mod 组合。请勿公开备份或未经检查的原始日志。

## 从源码重新打包

~~~powershell
python3 -B -X utf8 -m unittest discover -s tests -p "test_*.py"
python3 -B -X utf8 release.py ../PreviewBuild
~~~

最后一行从明确的文件清单生成 `source/`、前置、SDK、示例和 `SHA256SUMS.txt`。目标必须是新目录。该命令只生成本地文件。
