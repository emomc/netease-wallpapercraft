# 上架详情文案（网易 MC Studio · 组件详情）

适用版本：`1.2.3`（基础版，仅 WallpaperCraft，不含楼梯／墙／台阶扩展）
数值来源：本工程实际内容（2,417 方块、45 物品、237 配方、170 分组、1 创造分页、2,302 张方块贴图）。
许可证：上游 MIT，非官方发行版；署名见两个 pack 的 `LICENSE-WallpaperCraft.txt` 与 `CREDITS.txt`。

---

## 一、组件名称

首选（与工程 `EditName` 一致，便于审核核对）：

```
墙纸创造 · 装饰块+
```

备选：

```
WallpaperCraft 墙面工艺（网易版）
墙纸创造：2417 个装饰方块
```

## 二、一句话简介（≤ 80 字，可直接粘贴）

```
20 类墙面材质 × 115 款配色花纹，2,417 个装饰方块；画笔与模板右键即可改色、换花纹、调明暗，潜行还能把背包里的同款方块整批转换。
```

备选（更短，突出"整面墙"）：

```
把 20 类墙面材质、115 款配色搬进网易版：2,417 个装饰方块，一支画笔右键改色，潜行批量换装，整面墙一次成型。
```

## 三、详细介绍（长描述）

```
【一句话】
把 20 类墙面材质、115 款配色与花纹搬进网易版，一块画笔就能把整面墙改成你想要的样子。

【内容一览】
· 2,417 个装饰方块：20 类材质／花纹 × 8 种颜色 × 15 档明暗（青色为 10 档），全部独立注册，贴图沿用上游原图、不重新调色。
· 115 款羊毛地毯：1/16 格高，铺在地面；下方支撑被拆除或被水冲掉时自动变成掉落物。
· 2 个材料方块：压缩材料、硬化材料，配套压缩／解压与烧炼配方。
· 45 个工具：画笔 ×1、花纹模板 ×20、颜色印染 ×8、明暗印染 ×15、空白模板 ×1。
· 237 条合成配方：木板、羊毛等原版材料即可起手，全部默认解锁，进游戏就能在配方书里查到。
· 创造模式入口：1 个「墙纸创造」分页，内含 170 个分组，按花纹＋颜色归档，找方块不用翻列表。
· 345 款玻璃（磨砂／肌理／染色）：保留原始透明贴图与透光特性，同款玻璃相邻的接触面会自动剔除，堆叠时不再出现那层冗余暗面。

【怎么玩】
1. 起手：工作台里用「空白模板 + 材料」做出花纹模板，用「空白模板 + 染料」做出颜色印染，用「空白模板 + 同款方块」做出明暗印染；两个同款羊毛块可合成三个同款地毯。
2. 换颜色：手持画笔，右键已放置的装饰方块，在 8 种颜色之间循环切换。
3. 换花纹：手持花纹模板右键方块，只改花纹，颜色与明暗保持不变（地毯只接受羊毛花纹）。
4. 调明暗：手持颜色印染或明暗印染右键方块，直接指定目标样式。
5. 整批转换（潜行）：潜行状态下用模板右键一个方块，会把背包里所有同款方块一次性换成目标样式，数量、命名都保留，模板本身不消耗。
6. 手持切换（潜行）：潜行状态下"使用"手持的装饰方块，循环切换 15 档明暗（青色 10 档），不会误把方块放在脚下。
7. 灯光与玻璃：光晕灯、石灯自带满级亮度；三类玻璃可透光、不窒息，适合做窗与幕墙。

【兼容与性能】
· 目标网易运行时 3.9.0.401155，最低引擎 1.21.80，无需开启任何实验性玩法。
· 全部转换逻辑在服务端判定，多人同服表现一致；写入失败不会扣物品、也不会把方块替换成空气。
· 无自定义实体、无常驻大型循环；2,417 个静态方块，常规设备可直接加载。

【注意事项】
· 本作品为「基础版」，不包含楼梯、墙、台阶三种扩展形状；同一形状的旧扩展包请勿与本包同时加载。
· 停用或替换本包前请先备份存档：世界中已放置的方块会变成缺失内容。
· 建议先在新世界或开发测试环境体验一遍，再用于正式存档。

【署名与授权】
基于 MIT 许可的 WallpaperCraft（作者 Ommina）移植的独立版本，不是上游官方发行版。
原始贴图：AarronMc / oliviaoliviasson；木板贴图：toby20_。
许可证与署名文件随两个包一起分发。
```

## 四、分类与标签

- 组件类型：附加包（Add-On）／装饰与建筑
- 建议标签：`装饰方块`、`建筑`、`建材`、`墙面`、`玻璃`、`地毯`、`工具`、`多人`、`中英双语`、`无实验性玩法`

## 五、版本与更新日志（v1.2.3）

```
1.2.3
· 按基础版定位收敛内容：移除楼梯、墙、台阶三种扩展及其配方、模型、掉落表、分类与语言条目。
· 保留 345 款玻璃的内部面剔除修复：同款玻璃相邻面隐藏，外露面正常显示。
· 保留服务端 tick 回调的无参兼容修复，长时间游玩不再重复报错。
· 基础内容：2,417 个方块、45 个物品、237 条配方、170 个分组、1 个创造分页。
· 两个包版本、依赖与脚本版本同步为 1.2.3，UUID 与命名空间不变，旧存档中的基础方块不受影响。
```

## 六、上架素材建议

- 图标：256×256 PNG，建议用一块花纹方块 + 画笔的斜向构图，避免纯文字。
- 截图 3–5 张：① 同一面墙的 8 种配色对比 ② 15 档明暗渐变墙 ③ 三类玻璃堆叠无暗缝 ④ 170 个分组的创造分页 ⑤ 潜行批量转换前后。
- 演示视频（可选，30 秒内）：右键改色 → 换花纹 → 潜行批量转换 → 地毯失去支撑掉落。
- 详情页首屏文案建议直接复用「一句话简介」，第二段放「内容一览」。

---

## English version（如需双语详情）

Short description:

```
20 wallpaper patterns in 115 colourways: 2,417 decorative blocks plus a paintbrush and pattern presses. Right-click to recolour, re-pattern or re-shade, and sneak-click to convert your whole inventory at once.
```

Long description:

```
A NetEase Bedrock port of WallpaperCraft: 20 patterns × 8 colours × 15 shades (10 for cyan), 2,417 blocks in total.

• 2,417 decorative blocks with the original textures, no recolouring.
• 115 wool carpets (1/16 block high) that drop when their support is removed.
• 2 material blocks (compressed, hardened) with compression and smelting recipes.
• 45 tools: 1 paintbrush, 20 pattern presses, 8 colour presses, 15 shade presses, 1 blank press.
• 237 recipes, all unlocked from the start.
• One creative tab with 170 groups.
• 345 glass blocks with internal-face culling: contact faces between identical glass are hidden, outer faces still render.

How to play
1. Craft presses from a blank press plus a material, a dye, or a matching block.
2. Right-click a placed block with the paintbrush to cycle through the 8 colours.
3. Right-click with a pattern press to change only the pattern; colour and shade stay.
4. Right-click with a colour or shade press to set those directly.
5. Sneak-right-click with a press to convert every matching block in your inventory at once (quantity and custom names are kept, the press is not consumed).
6. Sneak-use a decorative block in hand to cycle its 15 shades without placing it.

Compatibility: target runtime 3.9.0.401155, minimum engine 1.21.80, no experimental toggles. All conversion logic is server-authoritative, so multiplayer stays consistent and failed writes never delete items or blocks.

Notes: base version only — no stairs, walls or slabs. Back up your world before enabling or removing the pack.

Licensing: an independent port of the MIT-licensed WallpaperCraft by Ommina; original textures by AarronMc / oliviaoliviasson, wood plank textures by toby20_. Not an official upstream release. License and credits ship inside both packs.
```

---

## 附：`manifest.json` description 建议（可选，改后需重新打包）

当前两个清单的 `header.description` 为：

```
WallpaperCraft NetEase port. Original textures and MIT attribution included.
```

若希望清单里也带上规模信息，可改为（**改动后需重新运行 `tools/package_addon.py` 并重跑离线测试**，否则发布包与工作区会不一致）：

```
WallpaperCraft NetEase port 1.2.3: 2,417 decorative blocks, 45 tools, 237 recipes. Original textures and MIT attribution included.
```
