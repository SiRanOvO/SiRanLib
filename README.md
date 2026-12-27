# SiRanLib for Tinkerlands

[English](README.en.md) · [快速上手](docs/quickstart.md) · [试玩示例](examples/README.md) · [许可证](LICENSE)

SiRanLib 帮你用 `foundry:machine` 这样的名字制作物品、写配方、给装备添加效果。简单的 Mod 可以独立发包。需要跨 Mod 查询或按目标计数时，多个 Mod 可以共用一份运行库。

**SDK 1.1.0** 支持[按需选择模块](docs/modules.md)，共享项目继续使用 **运行库 1.0.0**。开发者预览版面向 Windows 上的 Tinkerlands Steam 正式版单人模式。游戏更新后，先在测试世界核对相关内容。

## 该下载哪个文件

从本仓库的 Releases 选择对应的附件。

| 要做的事 | 下载 | 操作 |
| --- | --- | --- |
| 玩一个要求 SiRanLib 的 Mod | `SiRanLib.zip` | 退出游戏，在 Steam 中浏览 Tinkerlands 本地文件，将它和所需 Mod 的 ZIP 一起放进 `mods`，保持压缩格式。 |
| 自己制作 Mod | `SiRanLib-SDK.zip` | 解压到游戏目录外，用 Python 3.11 或更新版本构建。所有生成工具和离线词典都随包提供。 |
| 先玩再看源码 | `SiRanLib-Examples.zip` | 解压后阅读 README。选择一组 ZIP，`projects/` 下有对应的可编辑工程。示例包已含运行库。 |

玩家只需安装一份前置。升级时退出游戏，替换旧文件，删除改名后残留的重复副本。使用 ModList 时同时开启依赖方和前置。ModList 可选。SiRanLib 本身没有菜单，效果由调用它的 Mod 提供。日常使用独立 Mod 无需另装前置。

## 从一件装备开始

在 SDK 根目录运行以下命令。生成的工程可以挪走单独构建。

~~~powershell
python3 -B -X utf8 new_mod.py hillside ../Hillside --modules equipment --example-equipment
python3 -B -X utf8 ../Hillside/build.py
~~~

将 `Hillside/hillside_1.0.0.zip` 放进游戏的 `mods`，在单人测试世界的普通工作台用两份木头制作踏风戒指，戴上后移速加成提高 15%。修改 `src/content.json` 的 `movementSpeedPercent` 即可改变加成。[共享版示例](docs/equipment.md)还演示了连续命中回血。

## 开发文档

- [建项目、更新公共源码、诊断缺失前置](docs/quickstart.md)
- [物品命名、配方、建筑与旧地图限制](docs/content.md)
- [饰品、护甲、套装、计时和触发效果](docs/equipment.md)
- [接口速查、背包和存档、事件与跨 Mod 通信](docs/api.md)
- [打包、离线检查、隔离启动和备份恢复](docs/tools.md)

这个项目由 SiRanOvO 维护，与官方 Mod Tool 分开发布。反馈问题时请附游戏构建号、相关 ZIP 名、复现步骤和必要的日志行。若要分享报告，请先检查本机路径和个人信息。

## 授权

SiRanLib 原创代码、示例与文档采用 [MIT + No Capture License 1.1](LICENSE)（`LicenseRef-MITNC-1.1`，源码可见，含使用限制）。分发受许可覆盖的内容及直接修改时请保留完整许可和署名。项目模板会将其写入生成的 ZIP。独立创作的无关内容仍由作者自行授权。拼音数据使用 [pypinyin 0.55.0](https://github.com/mozillazg/python-pinyin) 生成，保留其 [MIT 许可](third_party/LICENSE-pypinyin.txt)。游戏与原版资源归各自权利人所有。
