# 按模块创建、同步和打包

[快速上手](quickstart.md) · [English](modules.en.md) · [接口速查](api.md)

## 从一个事件项目开始

在 SDK 1.2.0 根目录创建一个只监听事件的独立项目。下列命令中的 `../SignalMod` 须为新目录。

~~~powershell
python3 -B -X utf8 new_mod.py signalmod ../SignalMod --modules events
python3 -B -X utf8 sync.py --starter ../SignalMod --list
python3 -B -X utf8 ../SignalMod/build.py
~~~

`--list` 列出实际选择的模块和受管理文件。此例只同步 `siranlib.py`、`bundle.py`、`third_party/LICENSE-SiRanLib.txt` 和 `src/events.gml`。游戏内只装 `signalmod_1.0.0.zip`。要观察事件，可在自己的 `src/main.gml` 中写入以下代码。采集时，每次命中都会在调试日志输出交互对象类型。

~~~gml
function signalmod_HitLog(_event) {
    show_debug_message("harvest " + string(_event.kind));
}
OnModLoad(function() {
    signalmod_Listen("harvest.hit", "log", signalmod_HitLog);
});
~~~

## 选哪些模块

多个名字用空格分隔。独立项目要设置页可用 `--modules panel`。共享项目要注册装备并按名称查询物品，可用 `--shared --modules equipment items`。新建的共享项目默认要求运行库 1.1.0。

| 模块 | 能力 | 自动带入的功能 |
| --- | --- | --- |
| `widgets` | 独立模式的按钮、滚动、设置与搜索 | `--pinyin` 会选中此模块并带上词典和许可。单选控件不会打开面板。 |
| `panel` | 独立设置页、窗口与快捷键 | `widgets` 和 `events`。新项目默认提供 F7 清单示例。 |
| `events` | 事件订阅与分发 | 独立模式包含计时采样，可不带面板。 |
| `records` | 读写、恢复和迁移本 Mod 的记录 | 单人会话判断。 |
| `items` | 按名称查表、背包计数与增减 | 独立模式带 `events` 和会话判断。搭配 `widgets` 才包含物品格和提示。 |
| `content` | 在 `src/content.json` 定义物品、建筑和配方 | 内容编译、跨 Mod 材料检查及语言判断。脚本查表需另选 `items`。 |
| `equipment` | 装备、原生属性、条件、套装 | `content` 和装备构建表。共享模式还带 `effects` 和 `events`，供命中与受击触发使用。 |
| `contracts` | 提供或请求其他 Mod 的数据 | 仅共享模式。 |
| `effects` | 计数、冷却与状态查询 | 仅共享模式。无需定义装备也能调用。 |

共享项目通过 `src/dependency.gml` 取得选中的服务。`_Ready`、`_SessionReady` 和自己的 `_OnReady` 入口始终可用。物品定义仍由内容项目打包。`--example-content` 需要 `content`，`--example-equipment` 需要 `equipment`。不指定 `--modules` 时保留完整模板。旧项目没有 `modules` 时沿用原有同步范围。

## 以后怎样增减模块

编辑 `siranlib.json`，给上面的项目加上记录功能。只需改 `modules`，自己的版本、前置要求和其他字段保留。

~~~json
{
  "prefix": "signalmod",
  "pinyin": false,
  "services": true,
  "modules": ["events", "records"]
}
~~~

~~~powershell
python3 -B -X utf8 sync.py --starter ../SignalMod --list
python3 -B -X utf8 sync.py --starter ../SignalMod --write
python3 -B -X utf8 sync.py --starter ../SignalMod
python3 -B -X utf8 ../SignalMod/build.py
~~~

- 第一次预览找到差异时退出码为 1。`--write` 只更新本项目所选公共文件。再次核对一致时返回 0。列表顺序不改变打包顺序。
- 未选中的文件留在磁盘上，模板构建时忽略。同步保留 `build.py`、`siranlib.json`、`src/main.gml`、`src/content.json` 和已有 ZIP。新增面板时需自己接入[面板入口](../starter/main.gml)。移除面板时同步调整自有入口的调用。
- 若保留 `src/content.json`，请保留 `content`。清单含装备或套装时需 `equipment`。构建器会报告缺少的模块及常见的直接调用错误，失败时保留原 ZIP。动态回调仍需实机核对。
- 从 SDK 1.0.0 或自定义构建脚本迁移时，先对照[构建模板](../starter/build.py.in)合并模块选择和打包逻辑，保留原脚本编号、物品键、资源与版本。`sync.py` 不会替换项目的构建脚本。
