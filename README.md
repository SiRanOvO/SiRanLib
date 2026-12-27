# SiRanLib for Tinkerlands

[English](README.en.md) · [快速上手](docs/quickstart.md) · [试玩示例](examples/README.md) · [许可证](LICENSE)

SiRanLib 是 Tinkerlands 的共享前置。**运行库 1.1.0** 会记录每座岛上自定义建筑的编号，在模组加载顺序变化后按建筑标识恢复原来的建筑。支持 Windows Steam 正式版单人模式。

玩 [Tinkerlands Storage](https://github.com/SiRanOvO/TinkerlandsStorage/releases/latest) 请同时安装 `Tinkerlands_Storage_1.0.0.zip` 和 [SiRanLib.zip](https://github.com/SiRanOvO/SiRanLib/releases/latest/download/SiRanLib.zip)。**SDK 1.2.0** 是给 Mod 作者使用的开发工具。

## 该下载哪个文件

[下载最新版本](https://github.com/SiRanOvO/SiRanLib/releases/latest)

| 要做的事 | 下载 | 操作 |
| --- | --- | --- |
| 玩一个要求 SiRanLib 的 Mod | `SiRanLib.zip` | 退出游戏，在 Steam 中浏览 Tinkerlands 本地文件，将它和所需 Mod 的 ZIP 一起放进 `mods`，保持压缩格式。 |
| 自己制作 Mod | `SiRanLib-SDK.zip` | 解压到游戏目录外，用 Python 3.11 或更新版本构建。所有生成工具和离线词典都随包提供。 |
| 先玩再看源码 | `SiRanLib-Examples.zip` | 解压后阅读 README。选择一组 ZIP，`projects/` 下有对应的可编辑工程。示例包已含运行库。 |

玩家只需安装一份前置。升级时退出游戏，替换旧文件，删除改名后残留的重复副本。使用 ModList 时同时开启依赖方和前置。ModList 可选。SiRanLib 本身没有菜单。

## 第一次在旧世界启用

先备份角色和世界。保留上次正常游玩时的建筑 Mod 版本和顺序，启用运行库，逐岛核对已摆放建筑的位置和交互，确认正确后各保存一次。每座岛从这次保存开始有自己的编号记录。首次记录前已经错位的建筑需要从正常备份恢复。

以后保持运行库启用。已放置的建筑缺少定义时，游戏会退回主菜单，按提示恢复对应的 Mod 后重试。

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
