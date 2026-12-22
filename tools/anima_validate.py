#!/usr/bin/env python
"""Anima 提示词确定性校验器（不依赖 LLM）。

设计原则：**只报不猜**。
  * 机械可判定的（大小写 / 下划线 / 分隔符 / 上位词折叠 / token 预算）→ 直接给修正结果
  * 需要看图的语义冲突（发饰颜色到底是蓝还是紫）→ **只标记**，把决定权交回看图的那一步

    **两套目标**（--target；不指定时按输入自动选）：

    * `krea2`（**默认产出目标**）：纯英文自然语言，Qwen3-VL 分词器计 512 **硬**预算；
    * `anima`（旧通道）：Danbooru 标签流 ＋ 末尾 NL，T5 分词器计 512 参考预算。

    自动选择规则：只给了 `--nl` / `--nl-file`（没有 tag 输入）→ 按 krea2 校验；
    给了 `--tags` 或 `--tagger-json` → 按 anima 校验。

用法:
    # —— Krea 2（反推 / 创作 / 扩写三支都用这个）——
    python anima_validate.py --target krea2 --nl-file .work/krea2-prompt.txt
    python anima_validate.py --target krea2 --nl "A girl in a translucent raincoat, ..."
    # 想让"不受长度限制"的稿子通过（仍查形式问题）
    python anima_validate.py --target krea2 --nl-file long.txt --no-token-limit

    # —— Anima 双通道（仅在用户明确要求 tag 流时）——
    # 直接吃 pixai_tagger.py 的 --json 输出
    python anima_validate.py --tagger-json run.json
    # 或给一个逗号分隔的 tag 串
    python anima_validate.py --tags "1girl, solo, long_hair"
    # NL 段也一起算 token
    python anima_validate.py --tagger-json x.json --nl "Place the subject slightly right of center."

退出码: 0=已实现的检查项通过, 1=形式/冲突/预算/无法精确计数等问题, 2=命令行参数错误
（带 --no-token-limit 时跳过长度判定，仍检查形式、冲突及无法表示的字符）
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SEP = ", "
TOKEN_LIMIT = 512  # 本项目针对的 Anima 配置预算；其他前端/版本需核对实际限制。

# 随附 T5 分词器的 <unk> id；出现它意味着有字符无法表示。
T5_UNK_ID = 2

# ---------------------------------------------------------------- token 计数

def count_tokens(text: str) -> tuple[int | None, str]:
    """按 T5 通道计数；tokenizer 不可用则退回启发式估算。

    返回 (token 数, 计数方式)。tokenizer 来源优先级：
      ① 环境变量 ANIMA_TOKENIZER 指定的 tokenizer.json
      ② skill 自带的 models/t5_tokenizer/tokenizer.json

    本项目用随附 T5 分词器核算目标配置的 512 预算。
    模型版本及前端可能采用不同的截断与特殊 token 策略，需按实际配置核对。
    """
    cand: list[Path] = []
    if env := os.environ.get("ANIMA_TOKENIZER"):
        cand.append(Path(env))
    cand.append(HERE.parent / "models" / "t5_tokenizer" / "tokenizer.json")
    # 支持泛化用户缓存路径 ~/.cache/anima-tagger/models/...
    cand.append(Path.home() / ".cache" / "anima-tagger" / "models" / "t5_tokenizer" / "tokenizer.json")
    try:
        from tokenizers import Tokenizer  # type: ignore
        for p in cand:
            if p.exists():
                tok = Tokenizer.from_file(str(p))
                ids = tok.encode(text, add_special_tokens=False).ids
                tag = "exact(t5-sp)+unk" if T5_UNK_ID in ids else "exact(t5-sp)"
                return len(ids), tag
    except Exception:
        pass
    # 启发式仅供参考，不保证高估；普通分支不能据此确认预算合格。
    rough = len(re.findall(r"[A-Za-z0-9]+|[^\sA-Za-z0-9]", text))
    return rough, "estimate(rough)"


# ---------------------------------------------------------------- Krea 2 通道
#
# 事实依据：
#   * krea-ai/krea-2 docs/prompting.md：推荐自然语言、长而具体的描述；要渲染的文字加引号。
#   * krea-ai/krea-2 docs/expansion.txt：one cohesive paragraph，无 bullet / JSON / Markdown；
#     Faithfulness First，不添用户没暗示过的物体。
#   * 长度：Krea 2 **没有 512 或字数上限**。ComfyUI 侧
#     comfy/text_encoders/qwen3vl.py 给 Qwen3-VL 分词器的 max_length 是 99999999（不截断），
#     所以这里只报告词数/token，不拿长度判失败。
#
# 分词器：随附 Qwen2.5 的 tokenizer.json（与 Qwen3-VL 同一套 BPE，词表 151k 级别），
#         计数与实际 Qwen3-VL 分词器差异通常在 ±1% 内，用于参考足够。


def count_tokens_qwen(text: str) -> tuple[int | None, str]:
    """按 Qwen BPE 计数（Krea 2 文本通道）。找不到分词器返回 (None, 'unavailable')。

    查找顺序：
      ① 环境变量 KREA2_TOKENIZER
      ② 仓库 models/qwen_tokenizer/tokenizer.json
      ③ ~/.cache/anima-tagger/models/qwen_tokenizer/tokenizer.json
    """
    cand: list[Path] = []
    if env := os.environ.get("KREA2_TOKENIZER"):
        cand.append(Path(env))
    cand.append(REPO / "models" / "qwen_tokenizer" / "tokenizer.json")
    cand.append(Path.home() / ".cache" / "anima-tagger" / "models" / "qwen_tokenizer" / "tokenizer.json")
    try:
        from tokenizers import Tokenizer  # type: ignore
        for p in cand:
            if p.exists():
                tok = Tokenizer.from_file(str(p))
                return len(tok.encode(text, add_special_tokens=False).ids), "qwen-sp(≈qwen3vl)"
    except Exception:
        pass
    return None, "unavailable"


# 质量吹捧词：官方示例里一个都没有；它们只会稀释信息密度。
KREA2_QUALITY_WORDS = (
    "masterpiece", "best quality", "worst quality", "low quality", "high quality",
    "ultra detailed", "ultra-detailed", "hyperdetailed", "hyper detailed",
    "highly detailed", "insanely detailed", "extremely detailed", "perfect anatomy",
    "8k", "4k", "16k", "highres", "award winning", "award-winning",
    "trending on artstation", "best on civitai",
)

_CJK_RE = re.compile(
    r"[\u3000-\u303f\u3040-\u309f\u30a0-\u30ff\u3400-\u4dbf\u4e00-\u9fff"
    r"\uff00-\uffef\uac00-\ud7af]"
)

# 负向句：Krea 2 没有独立负向通道（Turbo 直接 CFG=0）。
# 短稿里不写；长文档（编辑主视觉）按惯例集中写成「约束段」——所以只提示，不判错。
_NEGATIVE_NOUNS = ("text", "watermark", "logo", "signature", "blur", "background",
                   "border", "frame", "caption", "ui", "people")

# 动作写太细的迹象：把「人在干嘛」拆成一堆肢体动作，会把模型的整体姿态先验拆碎，
# 俯拍/仰拍时还会退化回最常见的姿态（seiza → 半蹲）。只提示，不判错。
_POSE_PART_RE = re.compile(
    r"\b(shins?|ankles?|insteps?|pelvis|heels?|forearms?|wrists?|knuckles?|elbows?|spine)\b",
    re.I,
)
_POSE_COORD_PATS = (
    (r"tucked (?:beneath|under)", "tucked beneath"),
    (r"flat on the (?:stone|floor|ground|water)", "flat on the ground"),
    (r"(?:down|resting|settled) (?:on|onto) (?:her|the) heels", "hips on heels"),
    (r"directly above (?:her|his|their) hips", "shoulders above hips"),
    (r"bent (?:slightly )?(?:forward )?(?:at|from) the (?:waist|hips)", "bent at the waist"),
)

# 「肢体小动作」：手臂走向、手指怎么勾、重心落哪 —— 施工说明，不是「在干嘛」。
_LIMB_MOTION_PATS = (
    (r"\b(?:her|his|their|the) arms? (?:reaches?|reaching|extends?|extending|crosses|crossing|"
     r"comes?|coming|swings?|swinging|rests?|resting|slides?|sliding)", "arm trajectory"),
    (r"\b(?:reaches?|reaching|extends?|extending) (?:toward|towards|out)\b", "reaching out"),
    (r"\bhooked (?:through|around|over)\b", "hooked through"),
    (r"\bfingers? (?:curl|curls|curling|wrap|wraps|wrapping|grip|grips|gripping)\b", "fingers gripping"),
    (r"\b(?:shifts?|shifting|leans?|leaning) (?:her|his|their) weight\b", "weight shifted"),
    (r"\b(?:one|both) hands? (?:on|at|resting|gripping|holding)\b", "hand placement"),
    (r"\bsits? (?:on|back on) (?:her|his|their) heels\b", "sits on heels"),
    (r"\bbends? (?:slightly )?(?:forward|over) (?:at|from) the (?:waist|hips)\b", "bends at the waist"),
)


def check_pose_over_spec(body: str, hints: list[str]) -> None:
    """动作写太细只提示：只写「人在干嘛」，肢体怎么摆交给模型。"""
    parts = sorted({m.group(1).lower() for m in _POSE_PART_RE.finditer(body)})
    coords = [label for pat, label in _POSE_COORD_PATS if re.search(pat, body, re.I)]
    limb = [label for pat, label in _LIMB_MOTION_PATS if re.search(pat, body, re.I)]
    if len(parts) + len(coords) >= 3:
        hits = ", ".join(parts[:6] + coords[:4])
        hints.append(
            "动作写成了解剖图（" + hits + "）：身体部位/坐标 ≥3 处，"
            "模型会把姿态先验拆碎、退化回最常见的那一个（seiza → 半蹲/单膝）。"
            "只写人在干嘛（handing over a cup / upright, facing the camera），肢体怎么摆交给模型"
        )
    if len(limb) >= 2:
        hits = ", ".join(limb[:4])
        hints.append(
            "动作拆到肢体了（" + hits + "）：手臂走向、手指怎么勾、重心落哪都算施工说明，"
            "模型会同时做几件互相打架的事。压成一句「谁在干嘛」，只写一处"
        )

# 「白垩光」母题的特征写法：默认一个都不许出现，只有用户点名（--style baieguang）才放行。
# HARD = 一出现基本可以断定套了编辑版式；SOFT = 正常摄影词汇也可能用到，只提示不判错。
_BAIEGUANG_HARD = (
    "infinite pure-white", "infinite white", "pure-white void", "infinite white field",
    "percent of the image", "no more than one percent", "typography system",
    "registration mark", "graduation marks", "controlled glitch", "material progression",
    "editorial key visual", "editorial design plate", "ultra-premium", "printed poster",
    "letterspaced", "letter-spaced", "gold leaf", "strict hierarchy", "quiet black area",
    "titled",
)
_BAIEGUANG_SOFT = ("negative space", "halftone", "color hierarchy")

# 「AURORAL（极光旧梦）」风格 LoRA：六段式 + 结尾定妆句。
# 定妆句是逐字固定文本——漏写/改写/挪位置都会让脸部光影跑掉，所以 --style auroral 时判错。
AURORAL_TAIL = ("soft even frontal fill light on the face, both eyes clearly lit and visible, "
                "no shadow crossing the face")


def _squash(text: str) -> str:
    """折叠空白、统一小写、去掉尾部的句读，用于逐字比对固定句。"""
    s = re.sub(r"\s+", " ", (text or "").strip().lower())
    s = s.replace(" ,", ",").replace(" .", ".")
    return s.rstrip(" .;,")


# ---------------------------------------------------------------- 画幅比例
#
# 硬规则：**第一句就要报画幅**（wide 2:1 banner / tall 3:4 poster / square 1:1）。
# 理由：比例是构图的地基，埋在从句里等于没写——模型会按自己的默认比例去猜。

_COMMON_RATIOS = ((1, 1), (5, 4), (4, 3), (3, 2), (16, 9), (2, 1), (21, 9), (64, 27),
                  (3, 4), (2, 3), (9, 16), (1, 2), (4, 5))

_WORD_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
             "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
             "eleven": 11, "twelve": 12, "sixteen": 16}

_WORD_NUM_PAT = "|".join(sorted(_WORD_NUM, key=len, reverse=True))


def image_size(path: Path | str) -> tuple[int, int] | None:
    """读图片像素尺寸；PIL 不可用或读不出就返回 None。"""
    try:
        from PIL import Image  # type: ignore
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def describe_ratio(w: int, h: int) -> tuple[int, int, float, tuple[int, int]]:
    """返回 (约分后 w, 约分后 h, 宽高比, 最接近的常见比例)。"""
    g = math.gcd(w, h) or 1
    val = w / h
    best = min(_COMMON_RATIOS, key=lambda r: abs(r[0] / r[1] - val))
    return w // g, h // g, val, best


def find_declared_ratios(text: str) -> list[tuple[int, int, int, str]]:
    """找出提示词里声明的画幅比例，返回 [(位置, w, h, 原文)]，按出现顺序。"""
    found: list[tuple[int, int, int, str]] = []
    for m in re.finditer(r"\b(\d{1,2})\s*[:x×]\s*(\d{1,2})\b", text):
        a, b = int(m.group(1)), int(m.group(2))
        if 1 <= a <= 32 and 1 <= b <= 32 and not (a == b == 0):
            found.append((m.start(), a, b, m.group(0)))
    for m in re.finditer(rf"\b({_WORD_NUM_PAT})\s+to\s+({_WORD_NUM_PAT})\b", text, re.I):
        found.append((m.start(), _WORD_NUM[m.group(1).lower()],
                      _WORD_NUM[m.group(2).lower()], m.group(0)))
    if not found:
        m = re.search(r"\bsquare\b", text, re.I)
        if m:
            found.append((m.start(), 1, 1, m.group(0)))
    found.sort(key=lambda x: x[0])
    return found


def check_aspect(body: str, problems: list[str], hints: list[str],
                 image_path: Path | str | None = None) -> None:
    """画幅规则：第一句必须报比例；给了原图还要核对比例一致。"""
    first = re.split(r"(?<=[.!?])\s+", body.strip(), maxsplit=1)[0]
    in_first = find_declared_ratios(first)
    anywhere = find_declared_ratios(body)

    if not anywhere:
        problems.append("没写画幅比例：第一句要交代画幅（如 `a wide 2:1 banner` / "
                        "`a tall 3:4 poster` / `a square 1:1 cover`），否则比例靠模型猜")
    elif not in_first:
        problems.append(f"画幅比例只写在后文（{anywhere[0][3]!r}）："
                        "必须放进第一句，和媒介/主体一起交代")

    size = image_size(image_path) if image_path else None
    if image_path and size is None:
        hints.append(f"读不出图片尺寸，跳过画幅一致性检查：{image_path}")
    if not size:
        return

    w, h = size
    rw, rh, val, best = describe_ratio(w, h)
    orient = "wide" if val > 1.15 else ("tall" if val < 0.87 else "square")
    label = f"{w}×{h} → {val:.2f}:1 ≈ {best[0]}:{best[1]}（{orient}）"
    hints.append(f"原图 {label}")

    if not anywhere:
        return
    a, b = anywhere[0][1], anywhere[0][2]
    head = body[max(0, anywhere[0][0] - 12):anywhere[0][0]].lower()
    if val < 0.87 and re.search(r"\bwide\s*$", head):
        problems.append(f"画幅方向写反：原图是竖图（{val:.2f}:1），提示词写成 wide {a}:{b}")
    elif val > 1.15 and re.search(r"\btall\s*$", head):
        problems.append(f"画幅方向写反：原图是横图（{val:.2f}:1），提示词写成 tall {a}:{b}")
    err = abs((a / b) - val) / val
    if err > 0.04:
        problems.append(f"画幅不符：原图 {label}，提示词写的是 {a}:{b}"
                        f"（差 {err * 100:.1f}%，超过 4% 容差）")
    else:
        hints.append(f"画幅一致：提示词 {a}:{b} ≈ 原图 {val:.2f}:1")


def check_krea2(text: str, image_path: Path | str | None = None, style: str = "none") -> tuple[list[str], list[str]]:
    """Krea 2 提示词的确定性形式检查（不判断"像不像原图"）。

    返回 (problems, hints)：problems 会让退出码变 1；hints 只是建议。
    """
    problems: list[str] = []
    hints: list[str] = []
    body = (text or "").strip()
    if not body:
        return ["提示词为空"], []

    # ⓪ 画幅比例（第一句必须报）
    check_aspect(body, problems, hints, image_path)

    # ① 字符集：全英文 ASCII
    cjk = sorted(set(_CJK_RE.findall(body)))
    if cjk:
        problems.append("含中日韩/全角字符：" + " ".join(cjk[:12])
                        + "；Krea 2 训练分布是英文，请改写成英文")
    weird = sorted({c for c in body if ord(c) > 127} - set(cjk))
    if weird:
        problems.append("含非 ASCII 字符：" + " ".join(repr(c) for c in weird[:12]))

    # ② 权重 / 控制语法
    if re.search(r"\(\s*[^()]{1,80}:\s*-?[0-9]*\.?[0-9]+\s*\)", body):
        problems.append("含权重语法 (tag:1.2)——Krea 2 不解析，会被当普通文字")
    if "((" in body or "))" in body:
        problems.append("含嵌套括号 ((tag))")
    if re.search(r"\bBREAK\b", body):
        problems.append("含 BREAK 分隔指令")
    if re.search(r"\[[a-z0-9][a-z0-9 _-]{0,30}\]", body):
        problems.append("含 [tag] 形式的权重括号")

    # ③ 质量吹捧词
    low = body.lower()
    hits = sorted({w for w in KREA2_QUALITY_WORDS
                   if re.search(rf"(?<![a-z0-9]){re.escape(w)}(?![a-z0-9])", low)})
    if hits:
        problems.append("含质量吹捧词：" + ", ".join(hits) + "；改成具体材质/光线/工艺")

    # ④ Danbooru 标签流混入
    leaks: list[str] = []
    if re.search(r"\b\d+\+?(?:girls?|boys?|others?)\b", low):
        leaks.append("人数标签(1girl/2girls)")
    if re.search(r"\bsolo\b", low):
        leaks.append("solo")
    if re.search(r"\brating\s*:", low):
        leaks.append("rating 分级")
    if re.search(r"\blooking at viewer\b", low):
        leaks.append("looking at viewer")
    if re.search(r"\b[a-z]{2,}_[a-z]{2,}\b", body):
        leaks.append("下划线标签(long_hair)")
    if leaks:
        problems.append("混入 Danbooru 标签流：" + ", ".join(dict.fromkeys(leaks))
                        + "；请翻译成自然语言")

    # ④b 白垩光母题泄漏：默认判错，点名 --style baieguang 才放行
    def _marker(m: str) -> bool:
        # titled 按整词匹配，避免误伤 untitled / entitled
        return bool(re.search(r"\btitled\b", low)) if m == "titled" else m in low

    hard_hits = [m for m in _BAIEGUANG_HARD if _marker(m)]
    soft_hits = [m for m in _BAIEGUANG_SOFT if m in low]
    pct_n = max(
        len(re.findall(r"\b\d{1,3}(?:\.\d+)?\s*(?:%|percent)\b", low)),
        low.count("percent"),
        low.count("per cent"),
    )
    if style == "baieguang":
        if hard_hits or soft_hits:
            hints.append("已启用白垩光母题包：「" + ", ".join(hard_hits + soft_hits) + "」放行")
        if pct_n:
            hints.append(f"白垩光模式：{pct_n} 处百分比按版式语言放行")
    else:
        if hard_hits:
            problems.append("出现白垩光/编辑版式风格件：" + ", ".join(hard_hits)
                            + "；默认骨架不许用。确认用户点名了才加 --style baieguang，否则删掉")
        if pct_n:
            problems.append(f"写了 {pct_n} 处百分比：默认骨架不写百分比，"
                            "改成自然语言的颜色/占幅描述（白垩光模式才允许）")
        if soft_hits:
            hints.append("出现「" + ", ".join(soft_hits) + "」：可能是原图真实元素，"
                         "确认能在图上指认；不要为了版式感硬加")

    # ⑤ 负向内容
    if re.search(r"(?i)\bnegative\s*(?:prompt)?\s*:", body):
        problems.append("含独立的负向提示词字段；Krea 2 没有这个入口，整块删掉")
    neg = [n for n in _NEGATIVE_NOUNS
           if re.search(rf"(?i)\b(?:no|without)\s+(?:any\s+)?{n}s?\b", body)]
    if neg:
        hints.append("出现 no/without（" + ", ".join(neg) + "）：只放在最后一条约束句里；"
                     "不要散落到其他段")

    # ⑥ 引号配对（要渲染的文字才加引号）
    if body.count('"') % 2:
        problems.append("英文引号不配对；要渲染的文字请成对加引号")

    # ⑦ 结尾标点（AURORAL 定妆句不带句号，逐字命中时放行）
    tail_ok = False
    if style == "auroral":
        norm_body = _squash(body)
        norm_want = _squash(AURORAL_TAIL)
        if norm_body.endswith(norm_want):
            tail_ok = True
            hints.append("AURORAL 定妆句已就位：最后一行逐字命中")
        elif norm_want in norm_body:
            problems.append(
                "AURORAL 定妆句不在最后：它必须是整条提示词的最后一个句子"
                "（约束句放它前面），否则脸部光影会跑")
        else:
            problems.append(
                "缺 AURORAL 结尾定妆句：最后一行逐字加 `" + AURORAL_TAIL + "`"
                "（不改写、不翻译、不加句号）")

    # ⑦b 结尾标点
    tail = body.rstrip()
    if tail_ok:
        pass
    elif tail.endswith(","):
        problems.append("结尾是逗号；提示词要以句号收尾")
    elif not tail.endswith((".", "!", "?", '"')):
        problems.append("结尾不是英文句号/感叹号/问号")

    # ⑧ 段落：短稿 1~2 段；长文档 18~26 段都正常，这里只提示
    blanks = body.count("\n\n")
    if blanks >= 2:
        hints.append(f"共 {blanks + 1} 段：默认六段式 6~9 段 / 白垩光长文档 18~26 段，"
                     "确认你走的是哪一档")
    if style == "auroral" and blanks + 1 < 6:
        hints.append(f"只有 {blanks + 1} 段：六段式要求主体 / 镜头 / 光线 / 背景 / 色调 / 风格"
                     "各自成段，再加约束与定妆句")

    # ⑨ 动作写成解剖图（只提示，不判错）
    check_pose_over_spec(body, hints)

    return problems, hints


def krea2_main(args) -> int:
    """Krea 2 目标的校验主流程：形式检查 + 信息量报告（长度默认不设限）。"""
    text = (args.nl or "").strip()
    limit = args.max_tokens or 0            # 0 = 不设上限
    enforce = bool(limit) and not args.no_token_limit

    if args.edit:
        hints_prefix_edit = True
    else:
        hints_prefix_edit = False
    problems, hints = check_krea2(text, image_path=args.image, style=args.style)
    if hints_prefix_edit:
        hints.insert(0, "改图模式：除被点名替换/新增的那一项外，其余元素都必须能逐项对应原图；"
                        "确认没有新增原图不存在的道具、结构或场景")

    n_tok, how = count_tokens_qwen(text)
    words = len(re.findall(r"[A-Za-z0-9']+", text))
    if n_tok is None and limit:
        problems.append("Qwen 分词器不可用：无法核算 --max-tokens 预算"
                        "（运行 tools/setup.py 下载 models/qwen_tokenizer，或设 KREA2_TOKENIZER）")
    elif n_tok is not None and enforce and n_tok > limit:
        problems.append(
            f"超出 --max-tokens 预算：{n_tok} > {limit}；按 "
            "「背景装饰 → 同义重复 → 废话 → 次要材质」顺序压缩，保住主体锚点")

    if args.json:
        print(json.dumps({
            "target": "krea2",
            "style": args.style,
            "edit_mode": bool(args.edit),
            "tokens": {"count": n_tok, "method": how, "limit": limit or None,
                       "limit_enforced": enforce,
                       "over_by": max(0, (n_tok or 0) - limit) if limit else 0},
            "words": words,
            "image": (str(args.image) if args.image else None),
            "hooks": {"problems": problems, "hints": hints},
            "problems": problems,
            "text": text,
        }, ensure_ascii=False, indent=2))
        return 1 if problems else 0

    n_par = 1 + text.count("\n\n") if text else 0
    line = f"[krea2] {words} 词 · {n_tok if n_tok is not None else '?'} token（{how}）· {n_par} 段"
    if limit:
        line += f"　·　预算 {limit}"
    print(line)
    if not limit:
        print("[说明] Krea 2 没有 512 或字数上限，这里只报信息量，不拦长度；"
              "要卡长度请显式加 --max-tokens N")
    if hints:
        print("\n[提示]")
        for h in hints:
            print("  ~ " + h)
    if problems:
        print("\n[待处理]")
        for p in problems:
            print("  ! " + p)
    else:
        print("\n通过：形式检查合格。")
    return 1 if problems else 0


# ---------------------------------------------------------------- 规范化

def normalize_tag(t: str) -> str:
    """下划线→空格、小写、折叠空白。括号保留（Anima 链路不做转义）。"""
    t = t.replace("_", " ")
    t = re.sub(r"\s+", " ", t).strip().lower()
    return t


RATING_TAGS = {"general", "sensitive", "questionable", "explicit"}
FORBIDDEN_TAGS = {"masterpiece", "best quality", "worst quality", "low quality",
                  "ultra detailed", "break", "negative", "negative prompt"}


def clean_tags(raw: list[str]) -> tuple[list[str], list[str]]:
    """分级只属于打标元数据；成品中移除，其他标签保持顺序。"""
    normalized = [normalize_tag(t) for t in raw if normalize_tag(t)]
    removed = [t for t in normalized if t in RATING_TAGS]
    return [t for t in normalized if t not in RATING_TAGS], removed


def check_format(tags: list[str], nl: str = "", expansion: bool = False) -> list[str]:
    """只检查可确定的形式，不猜画师、词表外标签或句子语义。"""
    issues = []
    for tag in tags:
        if tag in FORBIDDEN_TAGS or re.fullmatch(r"score[ _]\d+(?:[ _]up)?", tag):
            issues.append(f"禁用标签：{tag}")
        if expansion and (re.search(r"\([^()]+:[0-9.]+\)", tag) or "((" in tag):
            issues.append(f"扩写分支不使用权重语法：{tag}")
    if nl.strip():
        value = nl.strip()
        if not value.endswith("."):
            issues.append("自然语言段必须以英文句号结尾")
        if value.startswith(('"', '“')) and value.endswith(('"', '”')):
            issues.append("不要用引号包住整段自然语言")
        if re.search(r"\bBREAK\b", value):
            issues.append("自然语言段含禁用分隔指令 BREAK")
        if re.search(r"(?im)^\s*negative(?: prompt)?\s*:", value):
            issues.append("自然语言段不能包含 Negative Prompt 区块")
    return issues


def check_tokens(count: int, method: str, tag_count: int, enforce: bool,
                 limit: int = TOKEN_LIMIT) -> list[str]:
    issues = []
    if enforce and method.startswith("estimate"):
        issues.append("分词器不可用：当前只有粗略估算，不能确认预算合格；请运行 tools/setup.py 检查环境")
    if "+unk" in method:
        issues.append("文本含当前 T5 词表无法表示的字符；请检查字符并使用规范英文")
    if enforce and count > limit:
        hint = ("标签层本身超限：保护用户明确锚点，优先删冗余、次要及低置信度标签"
                if tag_count > limit else "优先精简 NL；仍超限时保护用户锚点并精简次要标签")
        issues.append(f"token 超预算：{count} > {limit}；tag 层 {tag_count}；{hint}")
    return issues

# ---------------------------------------------------------------- 上位词折叠

_WORD_RE = re.compile(r"[a-z0-9()'\-]+")

def _words(t: str) -> set[str]:
    return set(_WORD_RE.findall(t))

# 修饰词白名单：只有当超串比它**多出来的词全部是修饰词**时才允许折叠。
#
# 判据：把"物体"折进"动作/别的物体"是语义错误（book←holding book、gun←gun sling），
# 黑名单永远列不全，所以用中心名词 + 非动词短语两道闸。
COLORS_MOD = {
    "black", "blonde", "brown", "blue", "white", "pink", "grey", "gray", "purple",
    "red", "green", "orange", "silver", "aqua", "platinum", "gold", "golden", "navy",
    "light", "dark", "pale", "bright", "deep", "pastel",
}
MODIFIERS = COLORS_MOD | {
    # 尺寸/程度
    "long", "short", "very", "absurdly", "medium", "large", "small", "huge", "gigantic",
    "flat", "big", "little", "oversized", "baggy", "tight", "wide", "narrow", "full",
    "half", "high", "low", "single", "double", "twin", "mini", "maxi", "micro",
    # 形制/材质/状态
    "pleated", "frilled", "striped", "plaid", "checkered", "polka", "dotted", "torn",
    "open", "closed", "wet", "sleeveless", "detached", "buttoned", "unbuttoned",
    "layered", "trimmed", "fur", "lace", "latex", "satin", "velvet", "sheer",
    "denim", "leather", "knit", "wool", "cotton", "silk",
    # 归属用名词（限定性用法）
    "hair", "neck", "arm", "leg", "ear", "eye", "head", "hand", "shoulder",
}


# 动作/关系动词：作为 keeper 的首词时，说明 keeper 是动词短语而非名词短语
ACTION_WORDS = {
    "holding", "wearing", "carrying", "using", "grabbing", "touching", "eating",
    "drinking", "reading", "riding", "hugging", "kissing", "licking", "sucking",
    "pulling", "pushing", "lifting", "throwing", "catching", "drawing", "aiming",
    "playing", "opening", "covering", "reaching", "pointing", "resting", "pouring",
    "adjusting", "twirling", "soaking", "sitting", "standing", "lying",
}


def _can_fold(victim: str, keeper: str) -> bool:
    """受害者能否被 keeper 折叠掉。

    判据：
      ① 词集包含：victim 的所有词都在 keeper 里
      ② **中心名词相同**：两者的最后一个词必须一样（hat ⊂ witch hat ✓；gun ⊂ gun sling ✗）
      ③ **keeper 不是动词短语**：keeper 的第一个词不能是动作动词
         （book ⊂ holding book ✗ —— 把"物体"折进"拿物体的动作"是语义错误）

    """
    vw, kw = _words(victim), _words(keeper)
    if not vw or not vw <= kw:
        return False
    vl, kl = victim.split(), keeper.split()
    if not vl or not kl:
        return False
    if vl[-1] != kl[-1]:            # ② 中心名词必须一致
        return False
    if kl[0] in ACTION_WORDS:       # ③ 不能是动词短语
        return False
    return True


def fold_redundant(tags: list[str], scores: dict[str, float] | None = None):
    """包含式冗余折叠（中心名词 + 非动词短语双闸）。

    多个候选都能覆盖受害者时，保留**置信度最高**的那个作为"因谁被删"。

    返回 (保留, [(被删, 因谁被删)], [(被闸拦下, 差点因谁被删)])
    """
    sc = scores or {}
    ordered = sorted(range(len(tags)), key=lambda i: (-len(tags[i]), i))
    kept: list[int] = []
    dropped: list[tuple[str, str]] = []
    blocked: list[tuple[str, str]] = []
    for i in ordered:
        t = tags[i]
        coverers: list[str] = []      # 能覆盖 t 且允许折叠
        blockers: list[str] = []      # 能覆盖 t 但不允许折叠
        for j in kept:
            k = tags[j]
            if t != k and t in k and _words(t) <= _words(k):
                (coverers if _can_fold(t, k) else blockers).append(k)
        if coverers:
            best = max(coverers, key=lambda k: sc.get(k, 0.0))
            dropped.append((t, best))
        else:
            if blockers:
                blocked.append((t, max(blockers, key=lambda k: sc.get(k, 0.0))))
            kept.append(i)
    kept.sort()
    return [tags[i] for i in kept], dropped, blocked

# ---------------------------------------------------------------- 槽位冲突（自建表）

def _suffix_slot(prefixes: list[str], suffix: str) -> set[str]:
    return {f"{p}_{suffix}" for p in prefixes} | {f"{p} {suffix}" for p in prefixes}

COLORS = ["black", "blonde", "brown", "blue", "white", "pink", "grey", "gray",
          "purple", "red", "green", "orange", "silver", "aqua", "blonde", "platinum"]

_C = [c for c in COLORS if c != "gray"]

# 角色级槽位：**多主体图整组跳过**——两个角色当然可以有不同的发色/瞳色。
# （实测踩坑：图 04 是两个角色，`black hair` + `white hair` 被误报成冲突。）
#
# ⚠️ **属性轴必须拆开**：颜色 / 图案 / 构造 / 长度 是不同的轴，跨轴的值可以并存。
# 合成一个槽位会把颜色、长度这类可复现信息静默抹掉。
CHARACTER_SLOTS: dict[str, set[str]] = {
    # —— 颜色轴
    "hair_color": _suffix_slot(_C, "hair"),
    "eye_color": _suffix_slot(_C, "eyes"),
    "hairband_color": _suffix_slot(_C, "hairband"),
    "neckerchief_color": _suffix_slot(_C, "neckerchief"),
    "cardigan_color": _suffix_slot(_C, "cardigan"),
    "sweater_color": _suffix_slot(_C, "sweater"),
    "dress_color": _suffix_slot(_C, "dress"),
    "skirt_color": _suffix_slot(_C, "skirt"),
    "shirt_color": _suffix_slot(_C, "shirt"),
    # —— 长度/尺寸轴
    "hair_length": {"long hair", "very long hair", "absurdly long hair", "short hair",
                    "medium hair", "very short hair", "bald"},
    "breast_size": {"flat chest", "small breasts", "medium breasts", "large breasts",
                    "huge breasts", "gigantic breasts"},
    "skirt_length": {"long skirt", "short skirt", "microskirt", "miniskirt", "maxi skirt"},
    "dress_length": {"short dress", "long dress", "minidress", "maxi dress"},
    # —— 图案轴
    "skirt_pattern": {"plaid skirt", "checkered skirt", "striped skirt", "polka dot skirt",
                      "argyle skirt", "houndstooth skirt", "floral skirt"},
    "dress_pattern": {"floral print dress", "plaid dress", "striped dress",
                      "polka dot dress"},
    # —— 构造/形制轴
    "skirt_form": {"pleated skirt", "frilled skirt", "denim skirt", "pencil skirt",
                   "tight skirt", "tiered skirt", "wrap skirt", "suspender skirt"},
    "dress_form": {"frilled dress", "sundress", "sailor dress", "pinafore dress",
                   "sweater dress", "shirt dress"},
    # —— 腿袜轴
    "legwear": {"pantyhose", "black pantyhose", "thighhighs", "black thighhighs",
                "white thighhighs", "socks", "kneehighs", "bare legs", "black legwear",
                "white socks", "black socks", "loose socks", "single sock"},
    # —— 姿势轴（多主体时跳过；单主体只能有一个主姿势）
    "pose": {"standing", "sitting", "squatting", "kneeling", "lying", "on back",
             "on stomach", "on side", "all fours", "crouching", "seiza", "wariza",
             "indian style", "bending over"},
}

# 画面级槽位：任何情况都要查（它们描述的是"这张图怎么拍的"，与人数无关）
IMAGE_SLOTS: dict[str, set[str]] = {
    "background_form": {"simple background", "blurry background", "white background",
                        "detailed background", "transparent background", "dark background"},
    "background_type": {"gradient background", "checkered background", "two-tone background",
                        "spotlight", "vignette"},
    "background_color": _suffix_slot(_C, "background"),
    "gaze": {"looking at viewer", "looking away", "looking down", "looking up",
             "looking back", "looking to the side", "looking at another"},
    "framing": {"full body", "upper body", "cowboy shot", "close-up", "portrait",
                "wide shot", "feet out of frame"},
    "orientation": {"from above", "from below", "from side", "from behind", "from front"},
}

# 分类词豁免表：这些 tag 的存在说明"同槽多值"是**真实**的（双色发、左右不对称），应当放行。
SLOT_SUPPRESSORS: dict[str, set[str]] = {
    "hair_color": {"colored inner hair", "streaked hair", "two-tone hair",
                   "multicolored hair", "gradient hair", "colored tips",
                   "multicolored hair", "hair streaks"},
    "eye_color": {"heterochromia", "multicolored eyes", "two-tone eyes"},
    "legwear": {"asymmetrical legwear", "uneven legwear", "mismatched legwear",
                "single thighhigh", "single sock", "single legwear", "asymmetrical legwear"},
    "background_form": {"gradient background", "two-tone background"},
    "pose": {"sitting", "squatting"},   # 坐姿与蹲姿可并存，不互斥
}

# 多主体标记
MULTI_MARKERS = {
    "2girls", "3girls", "4girls", "5girls", "6girls", "6+girls", "7+girls", "8+girls",
    "9+girls", "2boys", "3boys", "4boys", "5boys", "6+boys", "multiple girls",
    "multiple boys", "multiple others", "couple", "group", "duo", "trio", "threesome",
    "group sex", "twins", "siblings",
}


def detect_multi(tags: list[str]) -> tuple[bool, list[str]]:
    """自动判定是否多主体。**必须自动**——手工传 --multi 迟早会忘。"""
    present = set(tags)
    hit = sorted(present & MULTI_MARKERS)
    counts = [t for t in present if re.fullmatch(r"\d+\+?(?:girls?|boys?|others?)", t)]
    if any(int(re.match(r"\d+", t)[0]) >= 2 for t in counts):
        hit.extend(t for t in counts if t not in hit and int(re.match(r"\d+", t)[0]) >= 2)
    singles = sorted(t for t in counts if re.match(r"\d+", t)[0] == "1")
    if len(singles) > 1:
        hit.append("+".join(singles))
    return bool(hit), hit


def find_conflicts(tags: list[str], is_multi: bool = False) -> list[dict]:
    present = set(tags)
    slots = dict(IMAGE_SLOTS)
    if not is_multi:
        slots.update(CHARACTER_SLOTS)
    out: list[dict] = []

    # ① 结构 tag 互斥：solo 与任何"多人"标记不可能同时成立（1girl 不算多人）
    multi_detected, _ = detect_multi(tags)
    multi_present = (present & MULTI_MARKERS) | {
        t for t in present if re.fullmatch(r"\d+\+?(?:girls?|boys?|others?)", t)}
    if "solo" in present and multi_detected:
        out.append({"slot": "subject_count", "scope": "image",
                    "candidates": sorted({"solo"} | multi_present),
                    "needs": "solo 与多人标记不可能同时成立，必须删一边"})
    for kind in ("girl", "boy", "other"):
        counts = sorted(t for t in present if re.fullmatch(rf"\d+\+?{kind}s?", t))
        if len(counts) > 1:
            out.append({"slot": "subject_count_conflict", "scope": "image",
                        "candidates": counts, "needs": "同类主体人数矛盾，需按画面或意图定夺"})

    # ② 槽位多值（带分类词豁免）
    # 已知可叠的例外：`wide shot` 可以与 `full body` 同时成立（nai5 §3.9 明确列出）
    framing_ok = frozenset({"full body", "wide shot"})
    for name, members in slots.items():
        hit = sorted(present & members)
        if len(hit) <= 1:
            continue
        if name == "framing" and frozenset(hit) == framing_ok:
            continue
        sup = SLOT_SUPPRESSORS.get(name, set())
        if present & sup:
            continue
        out.append({
            "slot": name,
            "scope": "image" if name in IMAGE_SLOTS else "character",
            "candidates": hit,
            "needs": "看图或按意图定夺",
        })
    return out

# ---------------------------------------------------------------- 读文件

def read_text_sniff(path: Path | str) -> str:
    """读文本或标准输入，容忍不同终端写出的几种编码。

    若 path 为 "-" 或等价的标准输入指示，直接从 sys.stdin 读取；
    Windows PowerShell 5.1 的 `>` 写出 UTF-16LE，`Out-File -Encoding utf8` 带 BOM；
    pwsh 7 的 `>` 是 UTF-8 无 BOM。三种都吃，免得使用者先撞一次编码错误。
    """
    if str(path) == "-":
        if hasattr(sys.stdin, "buffer"):
            raw = sys.stdin.buffer.read()
            if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
                return raw.decode("utf-16")
            return raw.decode("utf-8-sig")
        return sys.stdin.read()

    p = Path(path)
    raw = p.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")


# ---------------------------------------------------------------- 主流程

def load_tagger_json(path: Path | str) -> tuple[list[str], dict[str, float]]:
    data = json.loads(read_text_sniff(path))
    recs = data if isinstance(data, list) else [data]
    tags: list[str] = []
    scores: dict[str, float] = {}
    for rec in recs:
        for key in ("character", "general"):
            for name, s in (rec.get(key) or {}).items():
                tags.append(name)
                scores[name] = max(scores.get(name, 0.0), float(s))
    return tags, scores


def per_record(args) -> int:
    """对多图 JSON 逐张校验，输出一张汇总表（E2E 用）。"""
    data = json.loads(read_text_sniff(args.tagger_json))
    data = data if isinstance(data, list) else [data]
    rows = []
    rc = 0
    for rec in data:
        tags = list(rec.get("character", {})) + list(rec.get("general", {}))
        norm, removed_ratings = clean_tags(tags)
        norm = list(dict.fromkeys(norm))
        folded, drops, blocked = fold_redundant(norm, {normalize_tag(k): v for k, v in
                                                       {**rec.get("character", {}), **rec.get("general", {})}.items()})
        is_multi, markers = detect_multi(folded)
        conflicts = find_conflicts(folded, is_multi=is_multi)
        text = SEP.join(folded)
        issues = check_format(folded, args.nl, args.no_token_limit)
        full_text = f"{text},\n\n{args.nl}" if text and args.nl else (text or args.nl)
        n_tok, how = count_tokens(full_text)
        limit = args.max_tokens or TOKEN_LIMIT
        issues.extend(check_tokens(n_tok, how, count_tokens(text)[0], args.enforce_limit, limit))
        if conflicts or issues:
            rc = 1
        rows.append({
            "image": Path(rec.get("image", "?")).name,
            "in": len(tags), "folded": len(folded), "dropped": len(drops),
            "tokens": n_tok, "token_method": how,
            "token_limit_enforced": args.enforce_limit,
            "is_multi": is_multi, "markers": markers,
            "conflicts": [f"{c['slot']}: " + " | ".join(c["candidates"]) for c in conflicts],
            "removed_ratings": removed_ratings, "problems": issues,
        })
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return rc


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=("anima", "krea2"), default=None,
                    help="目标模型：krea2=英文自然语言（默认产出目标）；anima=Danbooru 标签流＋NL；"
                         "不指定时：只给 --nl/--nl-file 走 krea2，给了 tag 输入走 anima")
    src = ap.add_mutually_exclusive_group(required=False)
    src.add_argument("--tagger-json", type=str, help="pixai_tagger.py --json 的输出文件路径，支持 '-' 表示从标准输入 stdin 读取")
    src.add_argument("--tags", help="逗号分隔的 tag 串")
    nl_src = ap.add_mutually_exclusive_group()
    nl_src.add_argument("--nl", default="", help="自然语言段；--target krea2 时即完整成品提示词")
    nl_src.add_argument("--nl-file", type=Path, help="从文件读取自然语言或长稿（不含标签段）")
    ap.add_argument("--multi", action="store_true", help="强制多人模式（正常会自动探测）")
    ap.add_argument("--enforce-limit", action="store_true",
                    help="anima 通道：重新启用 512 token 拦截（krea2 通道默认不设长度）")
    ap.add_argument("--no-token-limit", action="store_true",
                    help="放行长度：anima 无变化；krea2 用于把显式 --max-tokens 降级为提示")
    ap.add_argument("--max-tokens", type=int, default=0,
                    help="可选：krea2 通道卡一个长度预算（默认 0 = 不设限，Krea 2 无 512 限制）")
    ap.add_argument("--image", type=Path, default=None,
                    help="原图路径：核对提示词里的画幅比例是否与图片一致（反推时强烈建议带上）")
    ap.add_argument("--edit", action="store_true",
                    help="改图模式：只替换/只新增时用；会提醒逐项对照原图，确认没有新增原图不存在的道具、结构或场景")
    ap.add_argument("--style", choices=("none", "baieguang", "auroral"), default="none",
                    help="风格开关：none=默认只用骨架；auroral=极光旧梦 LoRA 六段式（额外要求结尾定妆句逐字、"
                         "并在最后一行）；baieguang=用户点名白垩光/白垩纪风格，启用母题元素包")
    ap.add_argument("--per-record", action="store_true",
                    help="输入是 pixai_tagger 的多图 JSON 时，逐张图分别校验（E2E 用）")
    ap.add_argument("--proposed", type=Path,
                    help="审计一个 LLM 给出的 tag 列表（逗号分隔或每行一个）：查发明 / 查过度删除")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出")
    args = ap.parse_args()
    if args.nl_file:
        args.nl = read_text_sniff(args.nl_file)

    # 只给 --image：量图模式——反推第一步，先把原图比例量出来
    if args.image and not (args.nl or "").strip() and not (args.tagger_json or args.tags):
        size = image_size(args.image)
        if size is None:
            print(f"[错误] 读不出图片尺寸：{args.image}", file=sys.stderr)
            return 2
        w, h = size
        rw, rh, val, best = describe_ratio(w, h)
        orient = "wide" if val > 1.15 else ("tall" if val < 0.87 else "square")
        if args.json:
            print(json.dumps({"image": str(args.image), "width": w, "height": h,
                              "ratio": round(val, 4),
                              "suggested": f"{best[0]}:{best[1]}", "orient": orient},
                             ensure_ascii=False, indent=2))
        else:
            print(f"[画幅] {w}×{h} → {val:.3f}:1 ≈ {best[0]}:{best[1]}（{orient}）")
            print(f"第一行照这个写：A {orient} {best[0]}:{best[1]} ...（与原图差 >4% 判失败）")
        return 0

    # 没显式指定目标时按输入推断：纯自然语言 → krea2；带 tag 输入 → anima
    if args.target is None:
        args.target = ("krea2" if (args.nl or "").strip() and not (args.tagger_json or args.tags)
                       else "anima")

    if args.target == "krea2":
        if not (args.nl or "").strip():
            print("[错误] --target krea2 需要 --nl 或 --nl-file 传入成品提示词", file=sys.stderr)
            return 2
        return krea2_main(args)

    if not (args.tagger_json or args.tags):
        print("[错误] --target anima 需要 --tagger-json 或 --tags", file=sys.stderr)
        return 2

    if args.per_record and args.tagger_json:
        return per_record(args)
    if args.tagger_json:
        raw, raw_scores = load_tagger_json(args.tagger_json)
    else:
        raw = [t for t in (x.strip() for x in args.tags.split(",")) if t]
        raw_scores = {}

    problems: list[str] = []

    # 1) 规范化（分数跟着规范化后的名字走，折叠时按分数挑保留项）
    norm, removed_ratings = clean_tags(raw)
    score_by_norm: dict[str, float] = {}
    for src, dst in zip(raw, [normalize_tag(t) for t in raw]):
        if dst:
            score_by_norm[dst] = max(score_by_norm.get(dst, 0.0), raw_scores.get(src, 0.0))
    changed = [(a, normalize_tag(a)) for a in raw if a.strip() != normalize_tag(a)]

    # 2) 去重（保序）
    seen, deduped = set(), []
    for t in norm:
        if t not in seen:
            seen.add(t)
            deduped.append(t)

    # 3) 上位词折叠
    folded, drops, blocked_folds = fold_redundant(deduped, score_by_norm)

    # 3b) 审计 LLM 给出的清单：输出必须 ⊆ 输入；差异也暴露"过度删除"
    audit: dict | None = None
    if args.proposed:
        txt = read_text_sniff(args.proposed)
        prop_raw = [t for t in re.split(r"[,\n]", txt) if t.strip()]
        prop, _ = clean_tags(prop_raw)
        prop_set, input_set = set(prop), set(deduped)
        invented = sorted(prop_set - input_set)
        dropped_vs_input = sorted(input_set - prop_set)
        audit = {
            "proposed_count": len(prop),
            "invented": invented,                     # 输入里没有 → 违反"不许发明"
            "dropped_vs_input": dropped_vs_input,     # 输入有、它删了 → 可能是过度删除，需人工裁
        }
        if invented:
            problems.append(f"审计：LLM 发明了 {len(invented)} 个输入里没有的 tag")

    # 4) 槽位冲突
    is_multi, multi_hits = detect_multi(folded)
    if args.multi:
        is_multi = True
    conflicts = find_conflicts(folded, is_multi=is_multi)

    # 5) 组装 + token
    #    tag 层单独也数一遍：它是固定开支，剩下的全是 NL 预算，这个数直接决定 NL 还能写多少。
    tag_text = SEP.join(folded)
    text = f"{tag_text},\n\n{args.nl}" if (tag_text and args.nl) else (tag_text or args.nl)
    n_tok, how = count_tokens(text)
    tag_tok, _ = count_tokens(tag_text)
    limit = args.max_tokens or TOKEN_LIMIT
    problems.extend(check_format(folded, args.nl, args.no_token_limit))
    problems.extend(check_tokens(n_tok, how, tag_tok, args.enforce_limit, limit))
    if conflicts:
        problems.append(f"{len(conflicts)} 个槽位有多值，需人工/看图定夺")

    result = {
        "input_count": len(raw),
        "normalized_changed": changed,
        "removed_ratings": removed_ratings,
        "deduped_removed": len(norm) - len(deduped),
        "folded": [{"dropped": d, "kept_because": k} for d, k in drops],
        "fold_blocked_by_action_word": [{"kept": k, "would_have_folded": v} for v, k in blocked_folds],
        "is_multi": is_multi,
        "multi_markers": multi_hits,
        "conflicts": conflicts,
        "final_tags": folded,
        "final_text": text,
        "tokens": {"count": n_tok, "method": how, "limit": limit,
                   "limit_enforced": args.enforce_limit,
                   "over_by": max(0, (n_tok or 0) - limit),
                   "tag_layer_only": tag_tok},
        "audit": audit,
        "problems": problems,
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"输入 {len(raw)} → 规范化后 {len(norm)} → 去重 {len(deduped)} → 折叠后 {len(folded)}")
        if changed:
            print("\n[规范化改动] " + ", ".join(f"{a!r}→{b!r}" for a, b in changed[:20]))
        if removed_ratings:
            print("\n[分级标签已移除] " + SEP.join(removed_ratings))
        if drops:
            print("\n[上位词折叠]")
            for d, k in drops:
                print(f"  - {d}  （被 {k} 覆盖）")
        if blocked_folds:
            print("\n[闸拦下：动作词超串，不折]")
            for v, k in blocked_folds:
                print(f"  - {v}  虽然 {k} 词集覆盖它，但多出来的是动作词")
        if conflicts:
            print("\n[槽位冲突 · 需人工定夺]")
            for c in conflicts:
                print(f"  * {c['slot']}: {' | '.join(c['candidates'])}")
        tok_line = f"\n[token] {n_tok} （{how}） / 参考上限 {limit}"
        if tag_tok is not None:
            tok_line += f"　·　tag 层 {tag_tok}　→　NL 参考余额 {max(0, limit - tag_tok)}（分隔符也占预算）"
        if n_tok > limit:
            tok_line += ("　·　--enforce-limit：超限即拦截" if args.enforce_limit
                         else f"　·　超出参考上限：只提示不拦截；T5 通道会在 {limit} 处截断尾部")
        print(tok_line)
        print("\n[最终 tag] " + SEP.join(folded))
        if args.nl:
            print("\n[最终文本]\n" + text)
        if audit:
            print(f"\n[审计 LLM 输出] 提出 {audit['proposed_count']} 条")
            if audit["invented"]:
                print("  ! 发明（输入里没有）：" + ", ".join(audit["invented"]))
            if audit["dropped_vs_input"]:
                print(f"  它删掉了 {len(audit['dropped_vs_input'])} 条输入里有的 tag（需人工裁）")
        if problems:
            print("\n[待处理]")
            for p in problems:
                print("  ! " + p)

    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
