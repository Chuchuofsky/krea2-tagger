# 白垩光长文档结构（仅点名白垩光时使用）

**参照物**：`github.com/lingdongbudong/Comfyui-K2-Editorial` —— Krea2「白垩光 / 未来奢华编辑主视觉」提示词插件。
它的成品是**单条 1500–2700 词、20–26 段的英文长文**，由固定编号的段落槽位拼成（`s01`…`s25`）。本文件把这套段序提炼成可复用的写作规范；**只有用户点名「白垩光 / 白垩纪 / baieguang / 无限白场编辑版式」时，才把默认六段式升级成这套 s01~s25 长文**——默认反推不用它。风格件（无限白场、负空间%、色盘%、画内排印、遮罩、崩坏、刻度、材质序列）也只在这个模式下写。

> 只借结构与方法论，不复用其母题原文（插件为 AGPL-3.0）。

---

## 零、结构总表（25 个槽位，按编号顺序）

| # | 槽位 | 职责 | 类型 | 段首定式 |
|---|---|---|---|---|
| s01 | **concept** | 画幅 + 唯一角色 + 核心视觉结构一句话（**画幅按原图实测，不许写死；母题/巨构只有图里真有才写；无画内文字时不写 titled，并跳过 s20**） | ✅ | `Create a <ASPECT> ultra-premium editorial key visual titled "<TITLE>", built around <母题>, featuring <角色> as the only physical character.` |
| s02 | **camera** | 机位高低、左右位置、占画面百分比、身体朝向 | ✅ | `Use a low three-quarter camera …, place her in the … third, occupying approximately <N> percent of the canvas.` |
| s03 | **action** | **唯一**核心动作 + 接触点 | ✅ | `Give her exactly one core action: …` |
| s04 | **motif** | 巨构母题的结构部件、是否被画框裁切 | ✅ | `Construct the dominant visual object as <母题>: …` |
| s05 | **material** | 材质按区分配（不是均匀混合），每区写边缘/反射/透射 | ✅ | `Assign materials by structural zone. …` |
| s06 | **sequence** | 同族元件沿路径排布、材质与形态渐变 | 条件 | `Build a stepped sequence of <N> … along <路径>.` |
| s07 | **subseq** | 次级小元件序列 | 条件 | `Add eight small … as a quiet secondary rhythm.` |
| s08 | **motion** | 画面里**唯一**的运动 | 条件 | `Make <X> the only true motion in the image.` |
| s09 | **support** | 建筑支撑 / 侧脊 / 结构桁架 | 条件 | `Add two tall architectural side-spines …` |
| s10 | **hair** | 头发与装置咬合（哪里实、哪里透明、哪里折射） | ✅ | `Integrate her … hair into <结构>: …` |
| s11 | **costume** | 服装由角色设计语言派生；轻量编辑感而非铠甲 | ✅ | `Dress her in an original <主题> costume derived from her recognizable design language: …` |
| s12 | **env** | 环境为无限白/暗场 + 少量建筑锚点 + **负空间百分比** | ✅ | `Build the environment as an infinite pure-white … , preserve approximately <N> percent clean negative space …` |
| s13 | **palette** | 色盘**百分比**（主色 / 辅色 / 强调色上限） | ✅ | `Use a strict color hierarchy: approximately <N> percent … , no more than <N> percent <强调色> …` |
| s14 | **graphics** | 平面语言：墨点 / 色块 / 半调 / 镂空条 | 条件 | `Drive the graphic language from <来源>: one large … ink bloom …` |
| s15 | **ui** | 刻度、标尺、点阵嵌进结构（不漂浮） | 条件 | `Integrate the interface into the physical structure. …` |
| s16 | **mask** | 遮罩 / 反色 / 镂空，**脸眼手永久豁免** | 条件 | `Apply masks while protecting the human focal core. …` |
| s17 | **glitch** | 受控崩坏，只发生在远端 | 条件 | `Use controlled glitch only at <远端>. …` |
| s18 | **deco** | 少量奢侈细节，只在连接点 | 条件 | `Add a final layer of fine luxury decoration without destroying hierarchy: …` |
| s19 | **second** | 第二构图：投影 / 反射 / 折射 | 条件 | `Use <反射/投影> as a second composition. …` |
| s20 | **type** | 画内排印：**标题 ≤3 词** + 编号，写清字体/材质/位置 | ✅ | `Place the exact readable title "<TITLE>" in <字体> on <材质>, and "<SUB / 09>" in small <颜色> type along <结构>.` |
| s21 | **light** | 三层光照：主光 / 边缘光 / 结构内反射 | ✅ | `Light the scene in three tiers: …` |
| s22 | **layers** | 景深 4~5 层，逐层点名 | ✅ | `Maintain four readable depth layers. Foreground: … Primary middle ground: … Background: …` |
| s23 | **medium** | 媒介与完成度（这到底是一张什么图） | ✅ | `Render the result as an exceptionally polished … that reads like …` |
| s24 | **constraint** | 约束段：集中所有 `No …` | ✅ | `No additional characters, no duplicate <角色>, no …, no face obstruction, no malformed hands.` |
| s25 | **closing** | 收尾：情绪落点 + 层级复述 | ✅ | `The final image should feel like …` |

**段的顺序按编号固定**；选写段没有内容就整段删掉，**不许乱序、不许合并成一段**。

**画幅按原图实测**（`<ASPECT>` 填 `2:3` / `16:9` / `21:9` 这类实测值，不许写死）；**反推时以原图为准**：原图没有画内文字，就不要写 `titled "…"`、也不要写 s20（否则模型真的会画排版字）。

---

## 零·五、白垩光模式里，母题元素也要点名才开

插件里的 25 段是**两样东西叠在一起**：通用写作骨架 ＋「白垩光」这个母题的风格约定。
**本文件整套只在点名白垩光时启用**（默认交付用六段式，见 `krea2格式规范.md` 第二节）；进入这个模式后，母题元素还要**同时满足**两个条件才允许写：

1. **用户明确点名**：「白垩光 / 白垩纪 / 白垩 / baieguang / K2-Editorial 那种 / 无限白场那种编辑版式」——**没点名就不开**；
2. 或者：**原图本身就有该元素**（图里真有无限白场、真有排印、真有 glitch）。

点名之后可以整套启用：无限纯白场、负空间百分比、色盘百分比、画内排印、遮罩镂空、受控崩坏、刻度 UI、素材渐变序列、黄金 torus。
没点名时，这些**一个都不写**。

| 类型 | 段 | 说明 |
|---|---|---|
| **骨架（本模式下必写）** | s01 s02 s03 s04 s05 s10 s11 s12 s21 s22 s24 s25 | 画幅、机位、唯一动作、主视觉对象、材质分区、头发咬合、服装、环境、光、景深、约束、收尾 |
| **条件（原图有才写）** | s06 s07 s08 s09 s14 s15 s16 s17 s18 s19 s20 s23 | 元件序列、次级序列、唯一运动、建筑支撑、平面墨点/半调、刻度 UI、遮罩、崩坏、奢侈细节、反射第二构图、画内排印、媒介完成度 |
| **形态可选** | s12 的“无限纯白 + 负空间百分比”、s13 的“色盘百分比” | 环境与色彩关系要写，但**量化写法**只在画面确实如此时用 |

**铁律：写进提示词的每一个元素，都必须能在原图上指认。**
插件的专属套路——无限纯白场、纯白负空间、标题排印、边缘 glitch、遮罩镂空、黄金 torus、材质渐变序列——**默认一律不写**；硬套的结果是模型去画一版原图里根本没有的美术指导版式。

反推时逐条自检：

1. 这张图里有“序列”吗（一排同族元件）？没有就不写 s06/s07。
2. 有画内文字吗？没有就不写 `titled`、不写 s20。
3. 背景是空的无限场吗？不是就别写 “infinite / no visible horizon”，也别套负空间百分比。
4. 有遮罩、崩坏、刻度这些设计痕迹吗？没有就不写 s14~s17。
5. 剩下的骨架段，按原图实情填内容。

---
## 一、长度与两种粒度

| 粒度 | 词数 | 段数 | 用途 |
|---|---|---|---|
| **长文档（默认）** | 1200~2500 | 18~25 段 | key visual / 海报 / 套装图；一个母题一张 |
| **裁减版** | 500~900 | 8~12 段 | 图片信息量中等，或用户要"别太长" |

**裁减版保留顺序不变的核心段**：`s01 → s02 → s03 → s04 → s05 → s10 → s11 → s12 → s13 → s21 → s22 → s24 → s25`
（也就是：概念 → 镜头 → 动作 → 母题 → 材质 → 头发 → 服装 → 环境 → 色盘 → 光 → 景深 → 约束 → 收尾）

> Krea 2 **没有 512 或字数上限**；长文的价值在分层思考，不在词数。

---

## 二、六条硬纪律

1. **只有一个核心动作**（s03）。写第二个动作，模型会画成两个人或两个焦点。
2. **材质按区分配**（s05），每区写"材质 + 边缘 + 反射/透射"，并沿结构渐变。
3. **百分比写死**：人物占画面（s02）、负空间（s12）、色盘（s13）。数字让构图可复现。
4. **脸、眼、手永久豁免**：遮罩、崩坏、玻璃、水切面都不许压到这三处。
5. **画内文字 ≤3 词**（s20），并写清刻/印在什么材质、什么字体、什么位置。
6. **负向集中**（s24）：所有 `No …` 一次说完，不要散落在正文。

---

## 三、可直接改写的句式（节选）

```text
s01  Create a wide 2:1 ultra-premium editorial key visual titled "<TITLE>", built around <母题>, featuring <角色> as the only physical character. Preserve her unmistakable identity: <发色/瞳色/发型/标志物>.
s02  Use a <low | shoulder-height | high> three-quarter camera at <位置>, and place her in the <left|center|right> third, occupying approximately <N> percent of the canvas.
s03  Give her exactly one core action: <主动作 + 接触点>. Keep the rest of the pose still; add no second action or prop.
s04  Construct the dominant visual object as <母题>: <部件1>, <部件2>, <部件3>, cropping <哪些边缘> so it reads larger than the frame.
s05  Assign materials by structural zone. <区A> is <材质> with <边缘/反射表现>; <区B> is <材质> … ; the transition reads as <怎么过渡>.
s10  Integrate her <发型> into the structure: the nearer <X> passes <路径>, appears <折射/放大> inside <材质>, and re-emerges as <形态>.
s11  Dress her in an original <主题> costume derived from her recognizable design language: <上装>, <下装>, <配饰>, <点缀色>.
s12  Build the environment as an infinite <pure-white|deep-black> <场地> with no visible walls or horizon. Preserve approximately <N> percent clean negative space, concentrated <在哪>.
s13  Use a strict color hierarchy: approximately <N> percent <主色>, <N> percent <辅色>, <N> percent <黑/金属>, no more than <N> percent <强调色>. Reserve <强调色> exclusively for <3~4 处>.
s20  Set the exact readable title "<TITLE>" in <字体> on <材质>, and "<SUB / 09>" in small <颜色> type along <结构边缘>.
s21  Light the scene in three tiers: a broad <主光> from <方向>, <边缘光> along <部位>, and <反射/焦散> inside <材质>.
s22  Maintain <four|five> readable depth layers. Foreground: … Primary middle ground: … with the sharpest contours. Background: … .
s24  No additional characters, no duplicate <角色>, no <母题冲突物>, no face obstruction, no malformed hands. Preserve a strict hierarchy: <1> first, <2> second, <3> third.
s25  The final image should feel like <一句话情绪 + 母题隐喻>.
```

---

## 四、反推时怎么落到这套结构（图片 ➔ 长文）

1. **先算画幅**（`2902×1444 → 2:1`），s01 第一句就要写。
2. 打标清单只当素材：**母题**是画面里那件"巨构"（装置 / 建筑 / 版式），先把它拆成"结构 → 材质 → 序列"。
3. **唯一动作**从人物身上找（接触点在哪、视线指向哪）。
4. **色盘**从原图读：主色 / 辅色 / 强调色，估个百分比。
5. **景深**从原图读：最前是什么、次中景是什么、背景是什么。
6. 原图是**平铺海报**时：保留版式语言（线框、色块、半调），把三维部分限制在画面内一个矩形区域（这套设计语法里很有效的一招）。
7. 写完自检：脸/眼/手有没有被遮罩或玻璃压住？有没有第二个动作？画内文字是不是超过 3 个词？

---

## 五、出处与许可

- 结构参照：`Comfyui-K2-Editorial`（© 灵冻不冻 / @lingdongbudong，AGPL-3.0）。本文件只提炼"段序 + 写法纪律"，不含其母题原文；要直接使用它的 553 条母题长文，请遵守其 AGPL-3.0 与素材授权说明。
- Krea 2 模型：`krea-ai/krea-2`，Krea 2 Community License。
