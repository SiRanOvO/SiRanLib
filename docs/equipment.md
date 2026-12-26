# 装备与触发效果

[主页](../README.md) · [English](equipment.en.md) · [饰品清单](../examples/equipment.json) · [护甲与受击示例](../tests/equipment_extra.json)

按[快速上手](quickstart.md)生成 `wayfarer` 共享工程。修改 `src/content.json`，构建器会生成原生物品、Buff、需要的回调和双语说明。用普通工作台和木头即可试戴三件饰品。

| 饰品 | 木头 | 观察结果 |
| --- | ---: | --- |
| `wayfarer:windstep` 踏风戒指 | 2 | 移速加成提高 15%。 |
| `wayfarer:last_stand` 背水护符 | 3 | 生命严格低于有效上限 30% 时，近战伤害加成提高 25%。 |
| `wayfarer:echo` 回响戒指 | 4 | 命中同一目标三次，恢复至多 12 点生命。每次有效命中刷新 4 秒窗口，每目标独立冷却 2 秒。 |

用 `new_mod.py hillside ../Hillside --example-equipment` 生成独立版，包含前两件。静态装备和普通属性由内容 Mod 提供。共享前置缺失、停用或不兼容时，回响仍可制作，说明会提示触发效果未启用。

## 定义装备

| 字段 | 写法和适用范围 |
| --- | --- |
| `slot` | `accessory`、`head`、`body` 或 `legs`。堆叠上限固定为 1。 |
| `name`、`description` | `["English", "简体中文"]`。名称必填，说明选填。 |
| `icon`、`sprite`、`handSprite` | 使用游戏资源名。每件都要图标，护甲另需穿戴贴图，胸甲还需手部贴图。可选护甲防御 `defense` 为正整数。 |
| `inInventory` | 仅饰品。`true` 使原生属性在背包内也有效，不能与命中或受击触发组合。 |
| `effects` | 原版 Buff 的全名数组，例如 `["tinkerlands:mp_max_100"]`。重复项由原版决定是否能叠加。 |
| `stats` | 属性和非零数值的映射，百分比直接填 15 或 -25。 |
| `condition` | `{"healthBelowPercent":30}` 仅限制这件装备的 `stats`。阈值大于 0 且不超过 100，不能同时修改自身生命上限。换装后可能隔一次更新才反映新的上限。 |
| `sets` | 清单顶层用套装全名定义 `pieces` 和 `stats`。至少两件本项目的不同装备，每件限一套，同组护甲部位不能重复。第一件承载奖励，穿齐生效，外观栏不计。 |

`stats` 可用字段如下。百分比最低 -100，暴击率最高 100。

- 上限用 `maxHealth`、`maxMana`。
- 移速和魔力消耗用 `movementSpeedPercent`、`manaCostPercent`。
- 伤害用 `meleeDamagePercent`、`rangedDamagePercent`、`magicDamagePercent`、`summonDamagePercent`、`musicDamagePercent`。
- 暴击用 `criticalChancePercent`、`musicCritPercent`。

## 触发和计时

下例是回响戒指物品里的字段。只适用于共享模式的佩戴型饰品。`onHit` 按受击目标计数，`onHurt` 按攻击者计数。需要正伤害和有效实例，一次挥动可能产生多次原生回调。

~~~json
{"onHit": {"hits": 3, "windowSeconds": 4, "cooldownSeconds": 2, "heal": 12}}
~~~

`heal` 为必填正整数。`hits` 默认为 1，单次触发省略 `windowSeconds`，多次触发必须填正数。`cooldownSeconds` 默认 0，冷却期间不计数。满血时触发也会消耗次数。成功时发布 `wayfarer:echo.onHit`，可用 `_Listen` 读取 `owner`、`target`、`damage`、`item`。事件代表已触发，实际回血受上限约束。

自定义计数器可以在自己的回调中使用以下片段，`_target` 是有效的目标实例。脚本直接依赖的接口可写进 `needsApi`，对应 `advanceEffect`、`effectState`、`clearEffect`。

~~~gml
var _hit = wayfarer_AdvanceEffect("mark", _target, 3, 4, 2, "wayfarer:echo");
if (_hit.status == "triggered") show_debug_message("mark ready");
var _state = wayfarer_EffectState("mark", _target);
~~~

- `_AdvanceEffect(name, target, hits, window, cooldown, worn)` 最后一项可省略。返回状态为 `stacking`、`triggered`、`cooldown`、`invalid` 或 `unavailable`。`target` 传 `undefined` 可做全局计时器。
- `_EffectState(name, target)` 可返回 `idle`、`stacking`、`cooldown` 或 `unavailable`。可用时读取 `stacks` 和剩余秒数 `remaining`。`_ClearEffect(name, target)` 返回是否清除成功。后两个函数省略目标即选全局计时器。
- 计数按项目、名称和目标隔离。暂停和过场冻结时间。切换角色或区域、目标消失、卸下最后一件绑定饰品会清除对应状态和冷却。重启不恢复计数。

[原版适配](../equipment_native.py)和[装备构建表](../equipment-layout.json)决定打包时使用的字段及编号。更新游戏后按[工具说明](tools.md)核对，原版编号变化时需重建内容 Mod。
