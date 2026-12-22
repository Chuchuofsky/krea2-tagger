# Krea 2 格式规范（默认目标 / 终极标准）

本文件是本项目**默认产出标准**。反推、创作、扩写三个分支的成品都以本文件为准；
`references/anima格式规范.md` 只在用户**明确要求** Danbooru 标签流（Anima 类双通道模型）时才启用。
要**白垩光**那种 1200~2500 词、18~26 段的长文（用户点名才开）另见 `references/krea2编辑主视觉.md`。

> 事实来源：Krea 官方 `krea-ai/krea-2` 仓库 `docs/prompting.md`、`docs/expansion.txt`、`encoder.py`、`README.md`，以及本机 ComfyUI `comfy/text_encoders/krea2.py` / `qwen3vl.py`。
> 关键结论：**文本编码器是 Qwen3-VL 12 层取样**；官方推荐**自然语言**、**长而具体的描述**，要渲染的文字**用引号包住**。
> 长度：官方参考实现 `encoder.py` 取 `max_length=512`（会截尾），但 **ComfyUI 实际用 `max_length=99999999`，不截断**——按档位控长度即可，没有 512 硬上限。

---

## 零、一句话读懂 Krea 2 想要什么

**用六段式骨架写一段英文提示词**：第一句交代画幅 + 体裁 + 一句话画面；随后按**主体 → 镜头 → 光线 → 背景 → 色调 → 风格**的固定顺序成段，风格段永远压轴（LoRA 发力最猛的地方），最后跟约束句与**结尾定妆句**。每段都写位置、尺度、机位、外观、服装、材质（动作只写一句「人在干嘛」，不拆肢体）；图里没有的元素直接跳过，不硬凑。它吃的是**自然语言描述**，不是 Danbooru 标签流。

> 插件 `Comfyui-K2-Editorial` 的 s01~s25 段序是**白垩光长文档**的专用结构，只在用户点名「白垩光 / 白垩纪 / baieguang / 无限白场编辑版式」时启用（见 `references/krea2编辑主视觉.md`）。默认反推**不用** s01~s25，也不写无限白场、负空间百分比、色盘百分比与画内排印。

---

## 一、硬规则（碰了就掉质量）

| # | 规则 | 为什么这么定 |
|---|---|---|
| 1 | **全英文、纯 ASCII** | 训练分布是英文 caption；中文/日文会被切成多个碎 token，白烧预算还降低语义密度。 |
| 2 | **成品整体包进单个 ```text 代码块**，内部按位置段组织 | 直接复制进 ComfyUI / API，不夹带任何 Markdown 记号（`#`、`*`、编号、列表符号）；段与段之间用空行。 |
| 3 | **第一句必须给「画幅 + 媒介 + 主体」** | 比例是构图地基（`wide 2:1` / `tall 3:4` / `square 1:1`），埋在从句里等于没写；读者（和模型）先读到什么就先抓什么。 |
| 4 | **用逗号分句或完整句子组织，禁止 Danbooru 标签流** | 写 `1girl, solo, long_hair` 这类短标签堆 Krea 2 读不懂；写成 `a girl with very long hair` / `long flowing hair` 才落在它的训练分布里。标签里不会出现下划线，**下划线一律不写**。 |
| 5 | **禁止权重语法**：`(tag:1.2)`、`((tag))`、`[tag]`、`BREAK` | Krea 2 没有这套解析器，这些符号会当普通文字被"画"出来或污染语义。强调靠词序与细节密度。 |
| 6 | **禁止质量吹捧词**：`masterpiece`、`best quality`、`8k`、`ultra detailed`、`award-winning`、`trending on artstation`、`score_9` | 官方示例全篇没有这类词。它是审美模型，靠具体的材质、光影、构图词提质量；空吹只会稀释信息密度。 |
| 7 | **负向只留最后一条约束句** | Krea 2 没有独立的负向通道（Turbo `CFG = 0`）。默认骨架在末段集中写一次「人数 + `no …`」，其余段一律正写；散落的"不要××"会白占预算、还可能激活不想要的概念。白垩光长文同理，所有 `No …` 收进 s24 一次说完。 |
| 8 | **禁止画师名** | 把风格翻译成**能看见的属性**：笔触、线稿、配色、颗粒、印刷质感、镜头语言。 |
| 9 | **要渲染的文字必须加英文引号**，并交代字形气质与位置 | 官方明确建议：`the words "OPEN 24 HOURS" in bold condensed sans-serif neon tube letters on the upper left window`。 |
| 10 | **没有硬截断，但要按档位控长度** | 官方参考实现 `encoder.py` 的 `max_length = 512` 只是那份代码的取值；**ComfyUI 的 Krea 2 文本编码器给 Qwen3-VL 分词器设的是 `max_length=99999999`（不截断）**。所以长文不会被砍尾巴，但也不该为凑字数注水。档位见第四节。 |
| 11 | **只写画面上看得见的东西** | 不交代谁在按快门、机位架在哪、画面里没有××、人物心里在想什么——写进去模型就去画它。 |
| 12 | **不写 emoji、颜文字、数学符号** | 同样会被当文字处理，且占预算。 |

---

## 二、交付结构（默认：六段式）

默认反推与创作都用这一套；**画幅从原图实测**，段内元素按图里有没有来取舍，**六段顺序不变**。

```text
<画幅：按原图实测，如 2:3 / 16:9 / 1:1 / 21:9>, <体裁>, <一句话画面>

<主体段：位置 + 尺度 + 动作（只写人在干嘛，不写肢体怎么动） + 表情视线 + 发型发丝 + 服装分层与配饰 + 道具>

<镜头段：景别 + 机位角度 + 焦段/透视 + 构图 + 景深>

Light: <主光方向与硬度 + 光比 + 轮廓光/反射 + 色温>

Background: <环境 + 远景 + 前景遮挡 + 空间层次>

Palette: <主色 + 补色点缀 + 饱和度 + 颗粒/介质>

Style: <风格语汇 + 笔触 + 印片/媒介完成度 —— 写给 LoRA 的锚点>

<数量> figures only; no ..., no ...            （约束段，可选）

soft even frontal fill light on the face, both eyes clearly lit and visible, no shadow crossing the face   （定妆句，必加）
```

- **六段顺序是硬性的**：主体 → 镜头 → 光线 → 背景 → 色调 → 风格。光线在背景之前、风格在色调之后；顺序一换，光会被当成背景、风格会被当成配色；
- **位置词留在主体段里**（`Centre` / `Left, small` / `Right, huge foreground` / `from the lower-left corner`），不再单开位置段；多人时一人一段，全部归在主体区块；
- 第一行的画幅**必须按原图实测**（读像素算 w:h），不能套固定值；
- 主体段写全：位置 + 尺度 + 动作 + 表情视线 + 发型发丝 + 服装各层 + 道具；每个主体段可写多句，**不许压缩**。**但「动作」只写一句「人在干嘛」**——手臂走向、手指怎么勾、重心、身体部位坐标一律不写（模型的姿态先验是整套的，逐肢体拆解＝同时执行几件互相矛盾的动作）；用户明确描述了某个肢体动作时才照写那一条，且不外扩。细节预算全部给外观（服装层次、磨损、材质、发丝、道具结构）；
- **巨构/主导物**（玻璃爆裂、巨建、悬浮板）并在主体段或背景段开头写清"是什么、在哪、怎么斜、边缘被谁压住"，不单独占段；没有就完全不写（**母题不是必填**）；
- **画内文字**：用英文引号包住，写清字形气质与位置，塞进它所在的那一段单起一句；没字就一句都不写；
- 光线段写"方向 + 硬度 + 冷暖 + 光比 + 受光面 + 阴影落点 + 轮廓光/反射/色散"；
- 背景段写"环境 + 远景 + 前景遮挡 + 谁压谁"，层次要能数得出来；
- 色调段写"主色 + 补色点缀 + 饱和度倾向 + 颗粒/介质"，最多 3 个颜色词；
- **风格段压轴**：写 LoRA 的语汇（媒介、笔触、印片、光晕、颗粒、年代感、配色倾向），是唯一允许形容整体气质的地方，也是 LoRA 真正吃劲的一段；
- 约束段只写一条：人数 + `no …`，集中写一次，不散落到各段；
- **结尾定妆句逐字复制**，放在最后一行：`soft even frontal fill light on the face, both eyes clearly lit and visible, no shadow crossing the face`（不改写、不加句号、不翻译；宽景背影也要加）；
- 段间空行；不写坐标表、百分比、markdown 记号。

### AURORAL 风格档（六段式 + 极光旧梦 LoRA）

本机 krea2 工作流的 Lora 堆常驻 `krea2_auroraNostalgia(极光旧梦)-AURORAL-1.1`（0.70 强度）。它把"极光/夜梦"和"复古印片"两套风格合在一起，**专门吃风格段**：

- 风格段词库：`aurora-lit night sky`, `dreamy halation around highlight edges`, `muted vintage color grading with lifted blacks`, `fine 35mm grain on a matte print`, `soft retro anime cel shading`, `hazy nostalgic atmosphere`, `gentle bloom without losing shadow detail`；
- 主体/镜头/光线/背景/色调五段照常写实，**不要在别的段里抢风格的活**（别在主体段写 "dreamy"，别在色调段写 "retro"）；
- 强度 0.7 是基准：想更浓调到 0.8~1.0（1.0 = 作者设计强度），想让它让位给别的 LoRA 降到 0.5~0.6；
- 结尾定妆句是这套风格的**固定搭配**，压住 LoRA 容易带来的"脸部横切阴影 / 眼神变暗"；
- 详细档案见 [`auroral-lora.md`](./auroral-lora.md)。

### 交付形态

| 模式 | 触发 | 形态 |
|---|---|---|
| **反推（默认）** | 发图 / 要提示词 | 六段式：内容全部来自原图，风格段收口 |
| **修改** | "只换 / 只加 / 保持构图" | 在反推稿上只改被点名项 |
| **白垩光长文档（点名才开）** | "白垩光 / 白垩纪 / baieguang / 无限白场编辑版式" | s01~s25 长文，见 `references/krea2编辑主视觉.md` |

### 排版

- 整体放一个 ```text 代码块；段间空行，不加小标题、编号、bullet；
- 逗号后一个空格，句子以句号收尾（唯一例外：结尾定妆句按原文逐字写，不带句号）；
- 第一句必须是「画幅 + 体裁 + 一句话画面」；
- **不写坐标表、不写百分比、不写"保留 N% 负空间"**——内部脚手架不进成品；成品每句都要能在图上指认。

### 反例

| 错误 | 为什么 |
|---|---|
| 画幅写死 `horizontal 16:9` | 每张原图比例都不同，写死等于让模型重摆构图 |
| 全篇一段靠逗号串 | 丢失层次 |
| 坐标与百分比写进成品 | 变成施工图，模型还会照着量化值硬凑 |
| 六段顺序被打乱（风格段提前、光线段挪到背景之后） | 光会被当成背景的一部分，风格会被当成配色的一部分 |
| 漏结尾定妆句 | 脸部容易重新出现横切阴影、眼神变暗；`--style auroral` 直接判错 |
| 没被点名就套 s01~s25 与白垩光元素 | 强行套版式，原图元素反而丢光 |

---

## 三、白垩光长文档结构（点名才用）

只有用户明确说「白垩光 / 白垩纪 / 白垩 / baieguang / 无限白场编辑版式」时，才把默认骨架升级为插件的 25 段编辑长文；段表、句式模板与示例见 [`krea2编辑主视觉.md`](./krea2编辑主视觉.md)，校验加 `--style baieguang`。

**骨架段（必写）**：`s01` 画幅+媒介+主体+核心结构 ｜ `s02` 机位与占幅 ｜ `s03` 唯一动作 ｜ `s04` 主视觉对象（有主导物才写） ｜ `s05` 材质分区 ｜ `s10` 头发咬合 ｜ `s11` 服装 ｜ `s12` 环境 ｜ `s13` 主色关系 ｜ `s21` 光 ｜ `s22` 景深 ｜ `s24` 约束 ｜ `s25` 收尾

**条件段（原图有才写）**：`s06`/`s07` 序列 ｜ `s08` 唯一运动 ｜ `s09` 支撑结构 ｜ `s14` 平面语言 ｜ `s15` 刻度界面 ｜ `s16` 遮罩 ｜ `s17` 崩坏 ｜ `s18` 细节装饰 ｜ `s19` 第二构图（反射） ｜ `s20` 画内排印 ｜ `s23` 媒介完成度

- 段间空行；不加小标题、编号、bullet；顺序不许乱；
- 白垩光自己的版式语言可以写负空间百分比与色盘百分比；默认骨架不许写；
- 原图没有画内文字 → 不写 `titled`、不写 `s20`；
- 白垩光长文档在 `s25` 之后同样要加结尾定妆句（见第二节）。

---

## 四、长度与档位（没有 512 硬截断）

### 事实

| 实现 | tokenizer 上限 | 结果 |
|---|---|---|
| 官方仓库 `krea-ai/krea-2` → `encoder.py` | `max_length = 512`、`truncation=True` | 超过 512 会被截尾 |
| **ComfyUI `comfy/text_encoders/qwen3vl.py:151`** | **`max_length = 99999999`** | **不截断，长文照读** |

本机跑的就是 ComfyUI 这套。所以：**写长文不会丢尾巴**，长度按档位自己控，别为凑字数注水。

### 三档长度

| 档位 | 词数 | 段数 | 什么时候用 |
|---|---|---|---|
| **短稿**（默认反推） | 150~350 | 6~8 段（六段 + 约束 + 定妆句） | 日常单图，快出 |
| **中稿** | 350~800 | 8~12 段 | 构图复杂、多人、机位与光位要求精确 |
| **长文档**（白垩光，点名才用） | 1200~2500 | 18~26 段 | key visual / 海报级；见 `references/krea2编辑主视觉.md` |

### 词数 ↔ token 换算（实测参考）

| 文本 | 词数 | Qwen token |
|---|---|---|
| 官方 high-fashion 示例 | 71 | 89 |
| 官方 beach 散文示例 | 83 | 108 |
| 单人简单图短稿 | 100~250 | 130~340 |
| 中稿 | 300~700 | 400~950 |
| 长文档 | 1200~2500 | 1600~3400 |

### 压缩优先级（要短的时候从下往上砍）

1. 背景装饰、远景杂物、天气修饰；
2. 重复的同义形容（`very soft, gentle, warm` → `soft warm`）；
3. "不写模型也会画"的废话（`keep the character sharp and clear`）；
4. 次要配饰的材质补语；
5. **绝对不砍**：媒介与风格、主体与人数、关键外观（发色发型瞳色）、服装主色与形制、正在发生的动作与接触点、构图景别。

### 校验（必须跑）

```powershell
& $PY "$SKILL\tools\anima_validate.py" --target krea2 --style auroral --nl-file "$SKILL\.work\krea2-prompt.txt" --image "<原图>"
& $PY "$SKILL\tools\anima_validate.py" --target krea2 --style auroral --nl-file "$SKILL\.work\krea2-prompt.txt" --image "<原图>" --edit
& $PY "$SKILL\tools\anima_validate.py" --target krea2 --nl-file "$SKILL\.work\krea2-prompt.txt" --style baieguang
```

- 退出码 **0** = 形式合格，可以交付；
- 退出码 **1** = 有明确问题（画幅缺失/不在第一句/与原图不符 / 混入标签流 / 权重语法 / 中日文字符 / 引号不配对 / 结尾不是句号 / 缺 AURORAL 定妆句 / 没点名却写了白垩光风格件），按 problems 改完重跑；
- **反推必须带 `--image <原图>`**：第一句画幅与原图差 >4% 直接判失败；
- 会打印 Qwen 分词器下的 token 数与词数，作为**信息量参考**，不拦长度；
- 想卡某个长度就加 `--max-tokens N`（例如海报要求 ≤700 词时用 `--max-tokens 900`），超了才判失败；
- 只给 `--nl` / `--nl-file`、不写 `--target` 时，校验器会自动按 krea2 处理（给了 tag 输入才走 anima）。

---

## 五、禁用清单（Krea 2 视角，逐条都有理由）

| 禁用项 | 说明 |
|---|---|
| **Danbooru 标签流** | `1girl, solo, long_hair, from below` —— Krea 2 不吃这套；改写成自然语言（`a girl`, `seen from a low angle`）。 |
| **下划线** | `long_hair` 一律不写；写 `long hair`。 |
| **权重语法** | `(tag:1.2)`、`((tag))`、`[tag]`、`BREAK` 全部不要。 |
| **质量吹捧词** | `masterpiece`、`best quality`、`8k`、`ultra detailed`、`award-winning`。 |
| **负向提示词 / 散落的负向句** | `negative prompt: ...` 永远不要；默认骨架只在最后一条约束句里集中写「人数 + `no …`」，其余段一律正写；白垩光长文把所有 `No …` 收进 `s24`。 |
| **画内文字写成小作文** | 要渲染的文字 **≤ 3 个词**，并写清刻/印在什么材质、什么字体、什么位置；字越多越容易画错。 |
| **画师名** | `by greg rutkowski` 之类；换成笔触、配色、光比、材质描述。 |
| **单列作品名** | 不要孤零零写一个 `blue archive`；角色出处写成自然语言（`the character Ui from Blue Archive`）。 |
| **引号包住整段** | 只有要渲染的文字才加引号；整段提示词不要套引号。 |
| **画外装置** | 谁在按快门、相机握在哪只手上、机位架在哪 —— 画里没有这台设备。 |
| **不可见的因果与心理** | "她正准备收伞"、"因为刚下过雨"；改成这一帧看得见的：伞骨上的水珠、地面的水洼。 |
| **中文字符 / emoji** | 全篇英文；`--target krea2` 会直接报出来。 |
| **改写的定妆句** | 结尾句必须逐字 `soft even frontal fill light on the face, both eyes clearly lit and visible, no shadow crossing the face`；换词、翻译、加句号都不算数（`--style auroral` 判错）。 |

---

## 六、词库（按需取用，别硬塞）

| 方向 | 可用表达 |
|---|---|
| **媒介** | `photograph`、`editorial portrait`、`digital painting`、`oil painting`、`watercolor wash`、`ink illustration`、`cel animation still`、`3D render`、`matte vinyl toy`、`risograph print`、`film still` |
| **风格 / 笔触** | `blocky painterly brushstrokes`、`clean ligne claire linework`、`meticulous stippling`、`cross-hatching`、`flat shading`、`soft airbrush gradients`、`thick impasto`、`high-contrast graphic composition` |
| **AURORAL 风格段**（极光旧梦 LoRA） | `aurora-lit night sky`、`dreamy halation around highlight edges`、`muted vintage color grading with lifted blacks`、`fine 35mm grain on a matte print`、`soft retro anime cel shading`、`hazy nostalgic atmosphere`、`gentle bloom without losing shadow detail` |
| **镜头 / 构图** | `extreme close-up`、`medium shot`、`full body`、`wide establishing shot`、`high-angle view`、`extreme low-angle view`、`shallow depth of field`、`macro lens`、`centered symmetrical composition`、`generous empty space` |
| **光线** | `soft directional studio lighting`、`hard key light`、`rim light`、`backlighting`、`golden hour sunlight`、`cinematic shafts of light`、`overcast diffuse light`、`high-key lighting`、`volumetric light` |
| **色彩** | `muted earthy palette`、`vibrant warm palette`、`high-contrast cyan and warm neutral tones`、`sepia-toned warmth`、`pastel palette`、`monochrome` |
| **质感** | `grainy paper texture`、`film grain`、`smooth vinyl texture`、`wet surface`、`specular highlight`、`iridescent`、`matte`、`brushed metal` |
| **动态** | `billowing`、`fluttering`、`swirling`、`drifting`、`caught mid-stride`、`hair blowing dynamically in the wind` |

---

## 七、参数对照（出图时按这个配，不影响提示词写法）

| 模型 | 步数 | CFG | 分辨率 | 备注 |
|---|---|---|---|---|
| **Krea 2 Turbo** | 8 | 0（禁用 CFG） | 1k ~ 2k | `mu = 1.15`；日常出图首选 |
| **Krea 2 RAW** | 52 | 3.5 | ≤ 1k | 不蒸馏底模，练 LoRA 用；推理也能用 |

> 提示词写法两者通用：**TRAIN on RAW, RUN on Turbo**。

---

## 八、校验边界

校验器只管**机械可判定**的东西：token 预算、字符集、禁用内容、标签流混入、权重语法、引号配对、结尾标点、结尾定妆句是否逐字在场。
"这段描述像不像那张图"、"锚点有没有丢"、"机位写反没有"——这些由**看图那一步**负责，校验器不猜。
