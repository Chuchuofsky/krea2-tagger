# Krea 2 Prompt Skill · anima-tagger（Krea 2 改写版）

把一句话的想法、一张参考图或一段旧提示词，写成可直接使用、可校验的 **Krea 2 提示词**；也可作为 Agent Skill 交给 Claude Code、DSH 等支持 Agent Skills 的助手调用。
【本skill不允许Claude使用】

> **来源说明**：本项目基于 [Vincent54122/anima-tagger](https://github.com/Vincent54122/anima-tagger)（MIT License）改写，主要把默认工作流从 Anima/Danbooru 标签流调整为 **Krea 2 自然语言提示词**，并保留原 Anima 通道作为兼容模式。本项目不是上游官方版本，与原作者无隶属或背书关系。
>
> 白垩光长文档的 `s01`–`s25` 槽位结构参考自 [lingdongbudong/Comfyui-K2-Editorial](https://github.com/lingdongbudong/Comfyui-K2-Editorial)；本仓库只借鉴其结构方法与写法，不包含该插件的代码或原文模板。

## 它能做什么

| 能力 | 输入 | 输出 |
|---|---|---|
| 反推提示词 | 一张图片 | 先量原图画幅与打标素材，再写成 Krea 2 六段式英文提示词；默认带 AURORAL 定妆句 |
| 原创导演 | 一句文字需求 | 从角色自身设定与主题出发，生成构图、服装、光色和画内文字方案 |
| 修改提示词 | 原图／原稿 + 指定改动 | 只改被点名的项，保留其余构图与信息 |
| 扩写提示词 | 已有短稿 | 按 Krea 2 结构补全或加密度；可选中稿与长文 |
| 多人提示词 | 两个及以上角色 | 逐人写位置、外观、服装、动作与归属，减少角色串味 |
| 白垩光长文档 | 需求中明确点名“白垩光／白垩纪”等 | 升级为 s01–s25 编辑主视觉结构：画幅、机位、唯一动作、巨构、材质、封面排版、色盘百分比、留白、约束等 |
| AURORAL 风格配合 | 默认 Krea 2 流程 | 六段式压轴 Style 段写 LoRA 语汇，并在最后一行逐字带定妆句 |
| 确定性校验 | 提示词文本 | 查画幅、标签流混入、权重语法、质量吹捧词、非英文字符、白垩光风格件误用、定妆句和 token 信息 |
| 本地图像打标（可选） | 图片 | PixAI tagger 输出 general / character 候选，作为反推素材；需要安装模型 |
| Anima 兼容通道（可选） | 用户明确要求 Danbooru 标签时 | 输出“标准 tag 串 + 尾部空间／光影自然语言” |

## 触发方式

### 作为 Agent Skill

本仓库符合 Agent Skills 约定：把整个项目目录放到助手的 skills 目录下，目录名保持为 `anima-tagger`。助手启动时读取 `SKILL.md` 的 YAML front matter（`name` 与 `description`），根据用户意图决定是否加载它；所以 **`SKILL.md` 是技能入口，`README.md` 是写给人看的项目说明**。

常见触发说法：

- “帮我反推这张图的 Krea 2 提示词”
- “根据这段文字，写一条 Krea 2 提示词”
- “把这张图改成……”

当请求涉及 Krea 2 提示词、反推、修改、扩写或多人设计时，助手会进入对应工作流。

### 白垩光必须显式点名

以下词才会启用 s01–s25 的“白垩光／白垩纪”长文档母题包（无限白场、负空间百分比、色盘百分比、排印、遮罩、受控崩坏等）：

`白垩光`、`白垩纪`、`白垩`、`baieguang`、`无限白场编辑版式`、`K2-Editorial 那种`

只写“要高级感”“海报感”“极简白背景”不会开启该模式。

### 各触发对应的文件

| 触发 / 需求 | 助手读取的文件 |
|---|---|
| 技能入口、总规则 | `SKILL.md` |
| Krea 2 默认六段式 | `references/krea2格式规范.md` |
| 白垩光／白垩纪长文档（显式点名） | `references/krea2编辑主视觉.md` |
| 图片反推 | `references/反推分支.md`、`references/krea2格式规范.md` |
| 纯文字原创 | `references/创作分支.md` |
| 已有提示词扩写 | `references/扩写分支.md` |
| 多人角色 | `references/多人提示词.md` |
| AURORAL 风格与定妆句 | `references/auroral-lora.md` |
| 明确的 Danbooru/Anima 标签流需求 | `references/anima格式规范.md` |

## 提示词结构

默认是六段式，顺序固定：

```text
画幅 + 媒介 + 一句话画面

主体（位置、尺度、动作、表情视线、发型、服装、道具）

镜头（景别、机位、透视、构图、景深）

Light: ...

Background: ...

Palette: ...

Style: ...

约束句

soft even frontal fill light on the face, both eyes clearly lit and visible, no shadow crossing the face
```

- 画幅在默认六段式里按原图实测；原创或无参考图时，按用户的明确画幅要求写。
- 多人时，主体区块内一人一段；镜头与光线等段落在主体之后。
- 风格段永远压轴，用来承载 AURORAL 的印片、颗粒、光晕等语汇。
- 结尾定妆句仅用于 `--style auroral`；背影／宽景镜头改用 `--style none`。
- 画内文字优先控制在 1–2 个短词，并写清材质、字体和位置；要印刷级排版时先生成无字底图，再后期叠字。
- 白垩光模式会把长文档扩展到 s01–s25；例如 `s01` 概念、`s03` 唯一动作、`s04` 主视觉对象、`s11` 服装、`s12` 环境与负空间、`s13` 色盘百分比、`s20` 画内排印、`s24` 约束、`s25` 收尾等。

## 安装

### 只使用 Agent 提示词能力

不需要安装模型。把完整项目目录放到 skills 目录即可，至少保留：

```text
anima-tagger/
├── SKILL.md
└── references/
```

其他目录（例如 `tools/`）用于命令行验证和图像打标，可按需保留。

### 命令行校验与本地打标

需要 Python 3.11 或更新版本。在项目根目录执行：

```powershell
python tools/setup.py
```

`setup.py` 会初始化独立的 `.venv-pixai-gpu` 环境，安装依赖，并按设备准备资源：

- 默认自动选择 NVIDIA CUDA 路线；没有 CUDA 时走 ONNX CPU 路线；
- 可强制指定：`python tools/setup.py --device cpu`；
- 国内网络可先设置镜像：`$env:HF_ENDPOINT = "https://hf-mirror.com"`（PowerShell）；
- 只做提示词校验、不运行本地图像打标时，可使用 `--skip-deps`／手动安装轻量依赖；完整安装最省心。

检查安装是否完整：

```powershell
python tools/setup.py --check
```

退出码为 0 表示环境就绪。如果只想在已有 Python 环境里安装依赖，可使用 `--no-venv`，但推荐让脚本创建独立 venv。

## 依赖与外部资源

| 部分 | 依赖 | 说明 |
|---|---|---|
| Agent Skill 写作／反推规则 | 无额外 Python 依赖 | 由支持 skills 的助手读取 `SKILL.md` 与 `references/` |
| 轻量校验／CPU 路线 | Python 3.11+、`onnxruntime==1.30.0`、`pillow`、`numpy`、`tokenizers`、`huggingface_hub` | CPU 路线不需要 PyTorch/CUDA；完整依赖见 `tools/requirements-cpu.txt` |
| GPU 本地图像打标 | `torch==2.8.0`（cu128）、`torchvision`、`transformers`、`timm`、`accelerate`、`safetensors` 等 | 由 `setup.py` 安装并拉取 PixAI 原版权重；完整依赖见 `tools/requirements.txt` |
| 图像打标权重 | `pixai-labs/pixai-tagger-v1.0` 或 ONNX CPU 版本 | **不随仓库分发**，由 `setup.py` 下载；许可见 `THIRD_PARTY_NOTICES.md` |
| 分词器 | T5 tokenizer（兼容 Anima）、Qwen tokenizer（Krea 2 token 计数） | 位于 `models/` 下；如缺失，Krea 2 校验仍可做形式检查，但 token 数可能显示不可用 |
| 图像处理 | Pillow | 量画幅、图片输入校验 |

模型权重和虚拟环境体积较大，已通过 `.gitignore` 排除；克隆后不要手动把它们提交到 Git。

## 命令行用法

以下示例同时给出 Windows 虚拟环境路径；Linux/macOS 将解释器换成 `.venv-pixai-gpu/bin/python` 即可。

### 1. 量原图画幅

```powershell
$PY = ".\.venv-pixai-gpu\Scripts\python.exe"
& $PY tools\anima_validate.py --image .\photo.png
```

### 2. 本地打标（可选）

```powershell
& $PY tools\pixai_tagger.py .\photo.png --device auto --general 0.17 --character 0.27 --json |
    Out-File .work\run.json -Encoding utf8
```

打标结果是素材清单，不是成品；助手应结合原图裁决误报，并按角色与场景重写为 Krea 2 自然语言提示词。

### 3. 校验 Krea 2 提示词

```powershell
# 默认 AURORAL 六段式：会检查结尾定妆句、画幅和形式
& $PY tools\anima_validate.py --target krea2 --style auroral --nl-file .\prompt.txt --image .\photo.png

# 白垩光／白垩纪模式：允许其母题与排版词汇
& $PY tools\anima_validate.py --target krea2 --style baieguang --nl-file .\prompt.txt

# 仅检查形式，不启用风格检查
& $PY tools\anima_validate.py --target krea2 --style none --nl-file .\prompt.txt
```

- 退出码 `0` 表示形式检查通过；`1` 表示存在需要修正的问题。
- Krea 2 没有硬性 512 token 上限；校验器默认只报告词数与 Qwen token 数。要限制长度可加 `--max-tokens N`。
- `--image` 会比对提示词首句画幅与原图比例，反推时务必带上。
- `--json` 可输出机器可读结果。
- `--style baieguang` 仅在你确实要白垩光母题时使用；默认 Krea 2 用 `--style auroral`。

### 4. 旧 Anima 通道（兼容）

只有明确要求 Danbooru 标签流时才走这里：

```powershell
& $PY tools\anima_validate.py --tagger-json .\work\run.json
& $PY tools\anima_validate.py --tags "<tag 串>" --nl "<自然语言段>"
```

## 项目结构

```text
anima-tagger/
├── SKILL.md                    # Agent Skill 入口（助手的触发与总规则）
├── README.md                   # 项目介绍（本文件应放在仓库根目录）
├── LICENSE                     # MIT 许可，保留上游版权声明
├── THIRD_PARTY_NOTICES.md      # 第三方资产与模型许可说明
├── references/                 # 规则与写作指南
│   ├── krea2格式规范.md
│   ├── krea2编辑主视觉.md
│   ├── 创作分支.md
│   ├── 反推分支.md
│   ├── 扩写分支.md
│   ├── 多人提示词.md
│   ├── auroral-lora.md
│   └── anima格式规范.md
├── tools/                      # 校验、打标与环境配置脚本
├── assets/                     # README 示例资源
└── models/                     # 分词器与下载落点（权重不入库）
```

## 许可与致谢

- 本仓库沿用 **MIT License**；原始版权归 **Vincent54122** 所有，详见 `LICENSE`。
- Krea 2 改写部分（包括相关规则、分支文档与校验适配）由本仓库维护者贡献；不改变上游原有版权与许可条件。
- 第三方模型、分词器、标签体系和资产不在 MIT 覆盖范围内，使用前请阅读 `THIRD_PARTY_NOTICES.md` 与相应上游许可。
- 白垩光长文档结构参考自 `Comfyui-K2-Editorial`（AGPL-3.0）；本仓库未包含其源代码与原始模板文本。

## 相关链接

- 上游项目：[Vincent54122/anima-tagger](https://github.com/Vincent54122/anima-tagger)
- 结构参考：[lingdongbudong/Comfyui-K2-Editorial](https://github.com/lingdongbudong/Comfyui-K2-Editorial)
- PixAI Tagger 权重：[pixai-labs/pixai-tagger-v1.0](https://huggingface.co/pixai-labs/pixai-tagger-v1.0)
