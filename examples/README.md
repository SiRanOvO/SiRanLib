# SiRanLib 示例

[English](README.en.md)

第一次建议试 **Wayfarer**。进入单人测试世界，在普通工作台用 4 份木头制作回响戒指。装备后，在生命未满时连续命中同一敌人三次，观察生命变化。

## 选择一组试玩

如果正在阅读 SDK 源码，先在 SDK 根目录运行 `python3 -B -X utf8 examples/build_all.py ../Demos`，然后打开 `Demos`。下载示例包的用户直接解压即可。

退出游戏，从 `mods/` **只取下表同一行**的 ZIP 放入游戏的 `mods` 目录，保留压缩格式。已有当前版前置时只留一份。示例共用部分名称和原版图标，分组试玩更容易分辨。请选择测试角色和世界，尤其不要在主存档里摆放示例建筑后再移除 Mod。

| 示例 | 安装的 ZIP | 在游戏里试什么 |
| --- | --- | --- |
| Wayfarer · 共享装备 | `SiRanLib.zip`、`wayfarer_1.0.0.zip` | 在工作台用 2、3、4 份木头分别制作踏风戒指、背水护符和回响戒指。移速 +15%，生命低于 30% 时近战伤害 +25%，回响第三击恢复至多 12 点。命中间隔达到 4 秒重置，每个目标独立冷却 2 秒。 |
| Hillside · 独立装备 | `hillside_1.0.0.zip` | 制作同样的前两件饰品，无需前置。 |
| Woodcraft · 物品和建筑 | `SiRanLib.zip`、`woodcraft_1.0.0.zip` | 用 1 份木头做木榫，再加 2 或 4 份木头分别制作旅行矮凳或旅行工作台。 |
| Amber + Joinery · 跨 Mod 配方 | `SiRanLib.zip`、`amber_1.0.0.zip`、`joinery_1.0.0.zip` | 木头 → 木板 → 木榫，每步消耗一件。开启调试日志可见 `3 planks = 21`。报价仅演示查询。 |
| TrailKit · 独立面板 | `trailkit_1.0.0.zip` | 进入世界按 F7。中文设置下输入 `bb` 查找背包，勾选后保存，重新打开确认。若快捷键冲突，查看进世界时的改键提示。 |

## 改一个数再试

每个项目的 `siranlib.json` 都列出了它选择的 `modules`。例如 TrailKit 只声明 `panel` 并开启拼音，Hillside 只声明 `equipment`。若要更改模块，在 SDK 1.2.0 目录运行 `python3 -B sync.py --starter 项目路径 --list` 预览，改用 `--write` 同步，再构建。仅修改数值或脚本时可以在工程内直接构建。

解压后的 `projects/` 中有六个可独立构建的工程。用 Python 3.11 或更新版本，在示例目录打开终端。将 `projects/wayfarer/src/content.json` 的 `heal` 从 12 改为 6，再运行以下命令。输出写到 `rebuilt/`，原示例包保持不变。

~~~powershell
python3 -B -X utf8 projects/wayfarer/build.py --out-dir rebuilt
python3 -B -X utf8 projects/wayfarer/dependencies.py mods/SiRanLib.zip rebuilt/wayfarer_1.0.0.zip
~~~

退出游戏，替换同名 ZIP 后重新启动。检查物品说明和第三击恢复量。用其他工程练习时，改 `src/main.gml` 写脚本，改 `src/content.json` 写内容。跨 Mod 示例先构建提供材料的项目。

~~~powershell
python3 -B -X utf8 projects/amber/build.py --out-dir rebuilt
python3 -B -X utf8 projects/joinery/build.py --mods rebuilt --out-dir rebuilt
python3 -B -X utf8 projects/joinery/dependencies.py mods/SiRanLib.zip rebuilt
~~~

[SiRanLib 许可](../LICENSE)为 MITNC-1.1。工程的 `third_party/` 和安装包保留适用的许可，含 TrailKit 使用的 pypinyin MIT 许可。
