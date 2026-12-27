# 用名称制作物品、配方和建筑

[主页](../README.md) · [English](content.en.md) · [完整清单](../examples/content.json)

从 SDK 目录运行以下命令。生成的 `Woodcraft/src/content.json` 包含木榫、旅行矮凳和旅行工作台。两种模板使用相同的清单格式。

~~~powershell
python3 -B -X utf8 new_mod.py woodcraft ../Woodcraft --shared --example-content
python3 -B -X utf8 ../Woodcraft/build.py
python3 -B -X utf8 build.py
python3 -B -X utf8 dependencies.py SiRanLib.zip ../Woodcraft/woodcraft_1.0.0.zip
~~~

## 先看一条配方

下面是清单中能单独使用的一部分。用它替换整个 `src/content.json` 后，普通工作台上会有一份木头制作一枚木榫的配方。若想继续测试建筑，保留生成的完整清单。

~~~json
{
  "items": {
    "woodcraft:peg": {"name": ["Wooden peg", "木榫"], "icon": "sprItemWood", "stack": 99}
  },
  "recipes": {
    "woodcraft:cut_pegs": {"output": "woodcraft:peg", "needs": {"tinkerlands:wood": 1}}
  }
}
~~~

- `woodcraft` 来自项目 `prefix`。新定义属于本项目，`tinkerlands` 留给原版，`siranlib` 留给库。冒号两侧各用英文字母或下划线开头，后接字母、数字或下划线。区分大小写，建议用小写英文。
- `name` 按英文、简中排列。`icon` 填游戏资源名。普通物品默认堆叠 999，建筑默认 1。穿戴物品见[装备清单](equipment.md)。
- `needs` 接受 1 至 8 种不同材料，数量用正整数。`output` 指向一件物品。每次产出一件，`amount` 只能为 1。可选的 `station` 默认是 `tinkerlands:working_table`。当前构建器只接受已验证的单件产出。
- `building` 要写 `style` 和 `sprite`。`stool` 适合一格摆件，`working_table` 复用普通工作台的交互和配方组。完整示例中，木榫加两份木头制成矮凳，木榫加四份木头制成工作台。独立制作菜单、任意占格或机器逻辑需要另写。

## 在脚本里查同一个名字

放进生成项目现有的 `woodcraft_OnReady`。下列例子使用完整清单。

~~~gml
var _seat = woodcraft_Item("woodcraft:seat");
var _object = woodcraft_Row("INTERACTABLE", "woodcraft:seat");
if (!is_undefined(_seat) && !is_undefined(_object)) show_debug_message(_seat.label);
~~~

构建器生成登记号和游戏使用的 `woodcraft@seat` 键。游戏原生 ID 可能是数字，也可能是字符串键。`_Row` 返回当前表的行号，换加载组合后可能改变。自己的记录保存 `woodcraft:seat`，使用时重新查询。改译名可以保留全名，已有存档使用的键、命名空间、显式 `id` 应保持稳定。

## 用另一个 Mod 的材料

~~~powershell
python3 -B -X utf8 examples/trade.py ../TradeDemo
python3 -B -X utf8 ../TradeDemo/joinery/build.py --out-dir ../TradeDemo/mods --mods ../TradeDemo/mods
python3 -B -X utf8 dependencies.py ../TradeDemo/mods
~~~

`joinery:make_peg` 使用 `amber:plank`。`--mods` 可多次指定 ZIP 或目录，构建器检查外部产物和材料在 `items/*.json` 中的键。缺失或重复时构建失败，原 ZIP 保留。省略参数会列出未核对的外部物品。两种模板都把引用写进 `itemRefs`，引用其他 Mod 的物品本身无需共享前置。原版键、运行中才创建的物品、工作台和开关状态仍需在游戏中确认。

## 旧地图和失败提示

如果原版材料、贴图或工作台失效，日志会显示 `SIRAN_CONTENT_FAIL` 和失败项。整批配方与建筑校验通过才会加入游戏表，原生加载器已读入的物品可能仍存在。缺少运行库时，内容 Mod 仍能注册资料齐全的静态内容，依赖共享服务的逻辑会暂停。

运行库 1.1.0 在单人模式下将建筑键与编号一起记入各岛的存档。读档时按键查找本次编号，在游戏创建建筑前转换对应的格子。保持已发布的建筑键稳定。已摆放建筑的定义缺失或记录损坏时，读档会中止。

旧世界先[备份并比较](tools.md)。保持上次正常的建筑 Mod 版本和顺序，启用运行库，逐岛检查原位置与交互，确认正确后逐岛保存。首次记录之前已经发生的错位需从正常备份恢复。
