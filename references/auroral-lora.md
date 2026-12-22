# AURORAL（极光旧梦）风格 LoRA 档案

本文件记录本机 krea2 工作流里常驻的那颗风格 LoRA：它是什么、装在哪、提示词该怎么配合它写。

---

## 一、身份

| 项 | 值 |
|---|---|
| 文件名 | `krea2_auroraNostalgia(极光旧梦)-AURORAL-1.1.safetensors` |
| 安装位置 | `E:\ComfyUI\models\loras\`（与其它 krea2 LoRA 同级，LoraManager 已收录） |
| 大小 / 结构 | 914,160,680 字节 · 513 个 BF16 张量（纯 LoRA 增量，不是整模型） |
| SHA-256 | `3e25bacbdf7754dcdef750b16a79c76c1c095e7593c1decac9b0c8b8b5353238` |
| 作者说明 | rank-concat 无损融合：`krea2_auroraDream2(极光梦境2)-AURORAL-1.0_3500步` + `AURORAL_Retro_v3_lr3500`，各 1.00；**权重 1.0 = 作者设计强度** |
| 工作流位置 | `krea2工作流.json` 的 `Lora堆_1` / `Lora堆_2` 两个 Lora Loader 各一条，模型 0.70 / CLIP 0.70，开启状态 |

> 它没有触发词（trigger words），风格靠提示词里的描述语汇和强度本身驱动，不靠咒语。触发词管理节点对它保持空即可。

---

## 二、强度

| 强度 | 效果 | 什么时候用 |
|---|---|---|
| 0.50~0.60 | 轻轻地上一层次色调与光晕 | 已经有别的强风格 LoRA 在抢，或只想借一点复古色 |
| **0.70（默认）** | 极光冷调 + 复古印片的平衡点 | 日常出图 |
| 0.80~1.00 | 风格压过其它 LoRA，颗粒与光晕明显 | 就是要"极光旧梦"那味儿 |

改强度在 Lora 堆节点里点开条目的滑块即可；改完提示词不用动。

---

## 三、在六段式里怎么用

它只吃**风格段**（第六段，全篇压轴）。其余五段照常写实：

| 段 | 它管不管 | 写法 |
|---|---|---|
| 主体 | 不管 | 外观、服装、姿态写实，**别写 "dreamy / nostalgic"** |
| 镜头 | 不管 | 景别、机位、焦段照常 |
| 光线 | 半管 | 写真实光位与光比；"光晕/泛光"留给风格段 |
| 背景 | 不管 | 环境、远景、遮挡照常 |
| 色调 | 半管 | 写主色与补色；"褪色/提升黑位"留给风格段 |
| **风格** | **全管** | 这里写透它的语汇，LoRA 才有劲可使 |

### 风格段词库（挑 3~6 个，别全塞）

- 极光侧：`aurora-lit night sky`、`faint green-violet aurora glow`、`polar night ambience`、`starlit haze`
- 复古侧：`muted vintage color grading with lifted blacks`、`fine 35mm grain on a matte print`、`soft retro anime cel shading`、`slight color fringing at the frame edges`
- 发光侧：`dreamy halation around highlight edges`、`gentle bloom without losing shadow detail`、`warm highlight rolloff`
- 整体：`hazy nostalgic atmosphere`、`soft-focus reminiscence`

### 风格段示例

```text
Style: soft retro anime cel shading over a muted vintage color grade with lifted blacks, faint green-violet aurora glow bleeding into the highlight halation, fine 35mm grain on a matte print, hazy nostalgic atmosphere that keeps the skin tones warm.
```

---

## 四、结尾定妆句（必加，逐字）

```text
soft even frontal fill light on the face, both eyes clearly lit and visible, no shadow crossing the face
```

- 放在整条提示词最后一行，约束句之后；
- 逐字复制，不改写、不加句号、不翻译；
- 它压的是这颗 LoRA 最容易犯的毛病：把脸压暗、把眼睛埋进阴影、在脸上留一道横切光斑。

---

## 五、校验

```powershell
& $PY "$SKILL\tools\anima_validate.py" --target krea2 --style auroral --nl-file "$SKILL\.work\krea2-prompt.txt" --image "<原图>"
```

`--style auroral` 会额外检查：结尾定妆句是否逐字在最后一行。缺了直接退出码 1。

---

## 六、常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| 风格没上来 | 风格段写得太泛（"anime style"）或强度低于 0.5 | 风格段换具体语汇，强度回到 0.7+ |
| 画面发灰、黑位发飘 | 复古色调叠太多层 | 风格段只留 3~4 个词，或强度降到 0.6 |
| 脸暗、眼睛没神 | 漏了定妆句，或光线段写了强侧光压脸 | 补定妆句；光线段改成正面柔光为主 |
| 和别的 LoRA 打架 | 其它风格 LoRA 也在 0.7 以上 | AURORAL 降 0.55，或把对方降到 0.4 |
