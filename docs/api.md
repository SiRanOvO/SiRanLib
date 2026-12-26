# 脚本接口速查

[主页](../README.md) · [English](api.en.md) · [触发和计时](equipment.md) · [服务清单](../shared.py)

以下函数名使用示例项目的前缀。项目名是 `amber` 时调用 `amber_Item`，换成自己的 `prefix` 即可。共享模式在 `_OnReady` 注册回调，每次恢复服务都会再执行一次。独立模式用生成的 `OnModLoad` 或自己的原生回调。两个模式的基础事件分别分发。

## 物品与背包

| 调用 | 返回和适用范围 |
| --- | --- |
| `amber_Ready()` | 仅共享。当前帧能否使用库服务。 |
| `amber_SessionReady()` | 单人角色存活、地图已初始化、区域一致时为真。背包和记录操作需要这个条件。 |
| `amber_Item("tinkerlands:wood")` | 返回 `id, key, label, icon, stack, tier`。找不到时返回 `undefined`。`key` 是游戏键。 |
| `amber_Row("ITEM", "amber:plank")` | 按全名查当前行，支持 `ITEM`、`BUFF`、`RECIPE`、`INTERACTABLE`，失败返回 `undefined`。 |
| `amber_BagCount("amber:plank")` | 背包数量，未知或未就绪返回 `undefined`。 |
| `amber_BagChange("tinkerlands:wood", -3)` | 正数发放、负数扣除。请按有符号的实际变动量 `moved` 结算。 |

只对普通、可堆叠的原版物品做数量交易。装备、蓝图、字符串 ID 或有收藏、升级、额外数据的同类堆叠受保护。`ok` 全部完成，`partial` 只完成一部分，`full` 没有空间，`insufficient` 数量不足且未扣除。`unknown`、`invalid`、`unsupported`、`protected`、`unavailable` 时没有变动。背包和记录的多步操作不能保证同时成功。

## 保存本项目的数据

记录按 Mod 和作用域隔离。`player` 跟角色，`world` 跟世界，`island` 在同一世界内区分具体岛屿。数据必须是能写为 JSON 的结构体。存名称，不存实例或临时行号。记录随游戏保存落盘。

~~~gml
var _record = amber_ReadRecord("player", "visits");
if (_record.status == "missing") {
    var _result = amber_WriteRecord("player", "visits", 1, {total:1});
    show_debug_message(_result);
}
~~~

- `_ReadRecord(scope, key, backup)` 的第三项可省略，传 `true` 指定上一份。`ok` 和 `backup` 可读取 `version`、`data`。另有 `missing`、`corrupt`、`unavailable`。当前记录损坏但上一份可用时，读取会报告 `backup`，不会自动覆盖。
- `_WriteRecord(scope, key, version, data)` 返回状态字符串。首次写入或同版本更新可返回 `ok`。无效参数为 `invalid`，不同版本为 `version_mismatch`。`_RestoreRecord(scope, key)` 显式恢复上一份有效记录。
- `_MigrateRecord(scope, key, target, convert)` 逐版调用 `convert(oldVersion, data)`。每步返回下一个版本的结构体，全部成功才提交。非结构体会返回 `migration_failed`。

## 事件和跨 Mod 查询

`amber_Listen("bag.change", "audit", amber_LogChange)` 以事件和订阅名登记，相同名称替换回调，传 `undefined` 取消。`amber_Emit("amber:open", data)` 同步分发并返回调用数。

| 事件 | 回调参数 |
| --- | --- |
| `drop.create` | 掉落实例。物品 ID 可能尚未写入，下一帧先检查实例仍存在。 |
| `harvest.hit`、`object.destroy` | 前者为 `object, kind, px, py`，后者为 `kind, i, j`。 |
| `mob.death`、`player.death` | 怪物实例或本地玩家。 |
| `bag.change` | 经本通道实际改变的 `client, key, moved, after`。 |

需要返回一个结果时，两个项目使用共享模式。[提供方](../examples/trade/amber.gml)在 `amber_OnReady` 中调用 `amber_Provide("price", 1, amber_Price)`，自动加本项目命名空间。返回布尔值，同名更新，传 `undefined` 撤销。参数 1 是双方约定的接口主版本。

~~~gml
var _reply = joinery_Request("amber:price", 1, {quantity:3});
if (_reply.status == "ok") show_debug_message(_reply.value);
~~~

[请求方](../examples/trade/joinery.gml)先监听 `amber:open` 再主动查询一次，双方任意启动顺序都能取得报价。`ok` 时读取 `value`，此例为 21。`missing` 表示未注册，`incompatible` 时可读取提供方的 `major`，`unavailable` 表示服务尚不可用。调用同步执行，回调错误由提供方修复。

## 独立模式工具

[设置页入口](../starter/main.gml)展示 `_Option`、`_CreatePanel`、`_Step` 和 `_Draw` 的调用顺序。自定义控件可参考[颜色选择器片段](../examples/picker.gml)。矩形格式为 `[x,y,width,height]`。每帧先处理 `_UIMouse`，再处理 `_UIClick` 和 `_UIScroll`。当 `pointer.closing` 为真时保持输入接管，直到 `_UIMouse` 返回假。物品格和提示见 [item_ui.gml](../src/item_ui.gml)。

`_Profile(true)` 开始采样。用 `_BeginSample()` 记录起点，`_EndSample("label", start)` 统计，`_Report()` 输出 `SIRAN_PROFILE`。`_Profile(false)` 清空并关闭。
