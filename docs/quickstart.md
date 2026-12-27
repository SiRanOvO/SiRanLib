# 从空目录到第一个 Mod

[主页](../README.md) · [English](quickstart.en.md) · [示例清单](../examples/README.md)

将 SDK 解压到游戏目录外。从包含 `new_mod.py` 的目录打开终端。命令使用 Python 3.11 或更新版的标准库。Windows 上如果 `python3` 不可用，把命令开头换成 `py -3`，先用 `py -3 --version` 确认版本。创建和构建可离线完成，无需安装 GameMaker、官方 Mod Tool 或其他 Mod 工程。

## 选接入方式

| 你的项目需要什么 | 创建选项 | 玩家安装 |
| --- | --- | --- |
| 设置页、物品、基础建筑、配方、原生属性或套装 | 默认独立模式 | 你的 ZIP |
| 支持中文全拼和首字母的设置页 | `--pinyin`，限独立模式 | 你的 ZIP |
| 共用脚本服务、跨 Mod 查询、命中或受击计时 | `--shared` | 你的 ZIP 和一份 `SiRanLib.zip` |

独立和共享项目都能引用其他 Mod 的静态物品，也能使用基础背包、记录和事件接口。共享模板从 `_OnReady` 入口开始，独立模板默认带清单面板。装备示例将入口替换成只提供装备的最小逻辑。

下列示例用 `--modules` 选择功能。可不传此参数保留完整模板。添加或移除模块、迁移旧项目时，请查看[模块与同步](modules.md)。

## 路线一　独立设置页

~~~powershell
python3 -B -X utf8 new_mod.py trailkit ../TrailKit --modules panel --pinyin
python3 -B -X utf8 ../TrailKit/build.py
~~~

目标目录必须是新目录。将 `TrailKit/trailkit_1.0.0.zip` 放到游戏 `mods` 中。进入单人世界按 F7，输入 `bb` 查找“整理背包”。勾选后保存，再打开核对。改键冲突时，以游戏中显示的新按键为准。

打开项目的 `src/main.gml`，找到 `trailkit_Options`，修改标签或添加选项。第一个参数是持久化设置键，后两项依次是英文、简中。可选第四参数决定默认开关。逻辑读取 `_p.saved.bag`，只有保存后才会改变。两种中文设置显示简体，其他语言显示英文。

## 路线二　共享装备

~~~powershell
python3 -B -X utf8 build.py --out-dir ../GearMods
python3 -B -X utf8 new_mod.py wayfarer ../Wayfarer --shared --modules equipment items --example-equipment
python3 -B -X utf8 ../Wayfarer/build.py --out-dir ../GearMods
python3 -B -X utf8 dependencies.py ../GearMods
~~~

第一行构建前置，第三行构建内容 Mod。检查通过后，`GearMods` 中的两个 ZIP 一起装入 `mods`。在普通工作台用 4 份木头制作回响戒指，按[装备说明](equipment.md)验证触发。修改 `Wayfarer/src/content.json` 后重建项目即可。

## 哪些文件自己维护

- `siranlib.json` 的 `prefix` 是命名空间和函数前缀。`requires.siranlib` 是最低前置版本，必须同主版本。若脚本必须使用某个接口，在顶层添加 `"needsApi": ["row", "request"]`。可用名称见运行库 ZIP 内 `siranlib.json` 的 `api`。装备构建器会自动声明所需触发接口。
- `build.py` 中的 `VERSION` 是你的 Mod 版本。首参使用正式的英文前缀，已有脚本登记号可通过 `--id` 沿用。
- 项目逻辑写在 `src/main.gml`。[物品和配方](content.md)写在 `src/content.json`。自行创建清单时将物品名前缀改为本项目的 `prefix`。
- 从 SDK 目录运行 `python3 -B sync.py --starter ../Wayfarer` 查看公共文件差异。确认后加 `--write` 同步，再重新构建。此命令会覆盖列出的公共文件，保留你自己的入口、内容清单、配置和 `build.py`。更新构建脚本可参考[当前模板](../starter/build.py.in)。

## 启动排查

成功时，调试日志会出现 `SiRanLib client=wayfarer state=ready`。`missing` 表示未找到前置，`paused` 表示前置更新已暂停，`incompatible` 表示版本或必需接口不符。检查前置是否重复、是否同时开启，运行库是否达到所需版本。`content_error` 时先搜索 `SIRAN_CONTENT_FAIL`，检查物品、配方和工作台。增删或替换 ZIP 需要退出游戏。

`_OnReady` 会在恢复服务时再次调用，适合注册监听、查询物品。奖励逻辑需自行避免重复发放。游戏原生回调先判断 `wayfarer_Ready()`，需要背包或记录时再判断 `wayfarer_SessionReady()`。更多见[接口速查](api.md)。
