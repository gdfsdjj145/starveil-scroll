<div align="center">

# StarVeil-Scroll V4

**面向手机竖屏连载的「1→3+ 屏无缝连贯高级条漫」双引擎开源 LoRA**  
*（基于 `Qwen/Qwen-Image` + `Qwen/Qwen-Image-Edit-2509` 双控像素锁架构）*

[![English](https://img.shields.io/badge/README-English-1f6feb?style=for-the-badge)](README.md)
[![中文](https://img.shields.io/badge/文档-简体中文-e11d48?style=for-the-badge)](README_ZH.md)
[![在线体验](https://img.shields.io/badge/一键在线体验-StarVeil_AI-f59e0b?style=for-the-badge)](https://starveilai.com)
[![Hugging Face 权重](https://img.shields.io/badge/Hugging_Face-StarVeil--Scroll--V4-ffd21e?style=for-the-badge&logo=huggingface&logoColor=black)](https://huggingface.co/kajianAI/StarVeil-Scroll-V4)
[![代码协议](https://img.shields.io/badge/代码协议-Apache_2.0-22c55e?style=for-the-badge)](LICENSE)
[![权重协议](https://img.shields.io/badge/权重协议-CC--BY--NC--4.0-8b5cf6?style=for-the-badge)](MODEL_LICENSE.md)
[![训练看板](https://img.shields.io/badge/SwanLab-训练全记录-0ea5e9?style=for-the-badge)](https://swanlab.cn/@gdfsdjj145/starveil-comic-layout)

<br/>

![StarVeil-Scroll V4 旗舰展示墙](assets/hero_v4_showcase.jpg)

> **手头没有 24–40GB 显卡？** 直接在 **[StarVeil AI (starveilai.com)](https://starveilai.com)** 一键在线生成商业级条漫、锁定 OC 角色库、0..1 框选精修与 6 语种漫画翻译；也欢迎体验我们的 MIT 开源 Agent Skills：**[starveil-comic-skill](https://github.com/gdfsdjj145/starveil-comic-skill)**。

</div>

---

## 为什么做 StarVeil-Scroll V4？

目前几乎所有文生图大模型与漫画 LoRA，哪怕画风再精致，生成的依然是**“单张闭合式 9:16 拼贴海报”**——放在手机上根本没有快看漫画 / KakaoPage / Webtoon 那种**向下滑动的连载呼吸感**。

真正的高级手机条漫同时依赖两套语法：
1. **流式留白与分镜重力**：45%+ 纯净呼吸留白（纯白 `#FFFFFF` / 纯黑渊 `#050508` / 氛围渐变）、锐利斜切硬边框、克制的破框出画（发丝/飘带/刀光/电弧）、错落阶梯式中文气泡；
2. **跨屏连贯叙事（1→2→3→N 屏）**：一个情绪高潮往往横跨 2–3 屏，必须同时锁住**前屏人物服饰画风**与**跨屏接缝物理像素连续性**。

**StarVeil-Scroll V4 用双引擎 LoRA 一次性打通这两件事：**

```mermaid
flowchart LR
    P1["第 1 屏分镜提示词"] --> V4A["V4-A LoRA\n(Qwen/Qwen-Image)\n步数衰减 1.1→0.55"]
    V4A -->|"路线 A：单次直出 1:2.6"| TALL["640×1664 原生\n两屏超长条漫（无需拼接）"]
    V4A -->|"路线 B：连载第 1 屏 (768×1344)"| S1["第 1 屏 S1"]
    S1 -->|"ctrl_1：前屏全图\n（人物/服饰/画风锁）"| V4B["V4-B 双控 LoRA\n(Qwen/Qwen-Image-Edit-2509)\n恒定权重 scale=1.0"]
    S1 -->|"ctrl_2：前屏底 25-28%\n贴至留白画布顶部（接缝像素锁）"| V4B
    P2["第 2..N 屏续画提示词"] --> V4B
    V4B --> S2["第 2..N 屏"]
    S2 --> GATE["底部留白门控拼接器\n（像素锁羽化 / 满幅留白呼吸带）"]
    S1 --> GATE
    GATE --> SCROLL["无缝 1→2→3+ 屏手机长卷"]
```

---

## 实测样张与盲测对比

### 1. 王牌亮点 #1：V4-A 原生 `1:2.6` 两屏超长条单次直出（`640×1664`）

无需拼接，一次前向推理直接生成接近两屏长度的手机连载长卷——纯白恋爱与暗黑赛博两种极端风格均告别海报拼贴味，中文气泡零错字：

| 纯白冬日咖啡馆告白（`white_cafe_tall`） | 暗渊赛博霓虹追逐（`dark_cyber_tall`） |
| :---: | :---: |
| <img src="assets/tall_01_cafe_confession.jpg" width="340"/> | <img src="assets/tall_02_cyber_chase.jpg" width="340"/> |

---

### 2. 王牌亮点 #2：100% 未见过剧本 `s04`（Base 2509 vs V4-B 实测对比）

`s04`（职场反杀）**从未参与 `V4-B` 任何一步训练**。原版 `Qwen-Image-Edit-2509` 会机械复制第一屏畸形的左右窗格结构，而 **`V4-B` 双控 LoRA** 顶部无缝承接纯白留白、顺势推演斜切反杀镜头，精准锁定男女主长相/西装/光影，零错字气泡「现在，谁解雇谁？」自然落于留白区：

![未见过故事 s04：Base 2509 vs V4-B 对比](assets/compare_s04_base_vs_v4b.jpg)

<details>
<summary><b>点击展开：s04 实拼 1→2 屏无缝手机长卷（0.00px 级平滑过渡）</b></summary>
<p align="center">
  <img src="assets/scroll_s04_1to2.jpg" width="420"/>
</p>
</details>

---

### 3. 端到端 1→2→3 屏无缝连贯盲测（`V4-A → V4-B → V4-B`，`768×3360`）

全新雪夜武士决斗（`grad_snow_samurai_3screen`）：`V4-B` 在 **接缝 1→2** 像素级锁住了拔刀手势与刀身反光，在 **接缝 2→3** 像素级锁住了覆雪红鸟居与木构神社，顺滑推演至银月斩击高潮：

![e2e_03 三屏分镜拆解](assets/e2e_03_samurai_triptych.jpg)
![e2e_03 1:1 接缝放大审计](assets/e2e_03_samurai_seams.jpg)

---

### 4. 核心消融实证：为什么 `V4-B` 必须全程恒定 `scale = 1.0`？

我们在端到端盲测中发现一条关键工程规律：
- **`V4-A`（文生图）** 适合步数衰减调度（有字 `1.10 → 0.60`，无字 `1.10 → 0.50`），能显著提升线条与字体锐度；
- **`V4-B`（双控续画）绝对不能后半程降权！** 一旦降到 `0.65`，基座 `Qwen-Image-Edit-2509` 偏爱复制 `ctrl_1` 的本能就会回渗（左图接缝处出现横向石阶截断剑尖）；**锁定全程恒定 `scale = 1.0`** 后（右图），石阶伪影彻底消失，烈焰顺着剑尖直贯下方眼部特写！

![V4-B 恒定 1.0 消融实证](assets/e2e_02_ablation_sched_vs_const10.jpg)

---

### 5. 训练演进实录（`Step 0 → 2400` · SwanLab 全程追踪）

完整 Loss 曲线与各阶段验证样张均记录在 **[SwanLab (`starveil-comic-layout`)](https://swanlab.cn/@gdfsdjj145/starveil-comic-layout)**。下图展示了 `V4-A` 从原版 `Qwen/Qwen-Image`（无留白满幅插画）一步步收敛出 45%+ 呼吸留白、锐利斜切分镜与零错字中文气泡的完整演进：

<details>
<summary><b>点击展开：V4-A Step 0 → 600 → 1200 → 1800 → 2400 完整训练演进对比图</b></summary>
<p align="center">
  <img src="assets/progression_v4a_0_to_2400.jpg" width="880"/>
</p>
</details>

> 完整架构设计与避坑指南（含 **底部留白门控拼接算法** 与 **40GB A100 FP8+bf16 40× 提速推理配方**）见 [docs/TECHNICAL_REPORT.md](docs/TECHNICAL_REPORT.md)。

---

## 权重清单与 SHA256 校验

| 权重文件 | 基座模型 | 规格 / 步数 | 大小 | SHA256 前 12 位 | 协议 | 推荐用途 |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **`starveil_scroll_v4a_t2i.safetensors`** | `Qwen/Qwen-Image` | `r=64, α=64` · 2,400 | 1.18 GB | `76c2841489f7` | `CC-BY-NC-4.0` | 第 1 屏开篇 + 原生 `1:2.6`（`640×1664`）两屏直出 |
| **`starveil_scroll_v4b_continue.safetensors`** | `Qwen/Qwen-Image-Edit-2509` | `r=64, α=64` · 1,200 | 1.18 GB | `df1eb93f9ea9` | `CC-BY-NC-4.0` | 主力双控续画权重（`ctrl_1` + `ctrl_2`） |
| **`starveil_scroll_v4b_continue_000000800.safetensors`** | `Qwen/Qwen-Image-Edit-2509` | `r=64, α=64` · 800 | 1.18 GB | `2b9104fba1fd` | `CC-BY-NC-4.0` | 轻拟合备选版（需要更大构图自由度时可选） |

- **Hugging Face 官方主仓（自动拉取）**：[kajianAI/StarVeil-Scroll-V4](https://huggingface.co/kajianAI/StarVeil-Scroll-V4)

---

## 5 分钟上手（单卡 24–40GB 显存直跑！）

内置 `fp8_lora_bf16` 加载器会通过 `torchao` `Float8WeightOnlyConfig()` **仅将冻结基座线性层量化为 FP8（常驻显存）**，同时保持 **所有 LoRA 适配器为 100% 纯 `bf16`**——在单张 A100-40GB 上实测 **`1.5 s/it`（约 55 秒/屏）**，比 PCIe 块级卸载快 **40 倍**！

### 1. 安装依赖

```bash
git clone https://github.com/gdfsdjj145/starveil-scroll.git
cd starveil-scroll
pip install -r requirements.txt
```

### 2. 命令行一键复现样张

```bash
# 复现原生 1:2.6 纯白咖啡馆恋爱超长条（仅需 V4-A）：
python scripts/generate_scroll.py --preset white_cafe_tall --out outputs/cafe_tall

# 复现原生 1:2.6 暗渊赛博追逐超长条（仅需 V4-A）：
python scripts/generate_scroll.py --preset dark_cyber_tall --out outputs/cyber_tall

# 复现端到端 1→2→3 屏雪夜武士连贯长卷（V4-A -> V4-B -> V4-B）：
python scripts/generate_scroll.py --preset grad_snow_samurai_3screen --out outputs/samurai_3screen

# 如果你已手动下载本地 .safetensors 权重：
python scripts/generate_scroll.py \
  --preset grad_snow_samurai_3screen \
  --v4a-lora ./checkpoints/starveil_scroll_v4a_t2i.safetensors \
  --v4b-lora ./checkpoints/starveil_scroll_v4b_continue.safetensors \
  --out outputs/samurai_local
```

### 3. 启动 Gradio 可视化工作台

```bash
python scripts/app_gradio.py
```

---

## 触发词速查表

| 维度 | 触发词 | 作用 |
| :--- | :--- | :--- |
| **核心引擎词** | `sv_webtoon_scroll`（V4-A）· `sv_scroll_continue`（V4-B） | 激活手机流式条漫排版语法 / 双控续画像素锁 |
| **段落节奏词** | `sv_scroll_start` · `sv_scroll_mid` · `sv_scroll_climax` · `sv_scroll_tall` | 控制开篇 / 承接中段 / 高潮大格 / 原生 `1:2.6` 两屏长卷 |
| **留白氛围词** | `sv_white_gutter` · `sv_dark_gutter` · `sv_grad_gutter` | 纯白留白 `#FFFFFF` / 纯黑深渊 `#050508` / 雪夜或雨夜渐变 |
| **风格控制词** | `sv_breakout` · `textless` | 启用克制破框出画 / 纯画面无气泡模式 |

---

## 坦诚的已知局限

1. **首屏底边气泡裁切**：若 `V4-A` 将第二枚气泡画得过于贴近底边导致截断半行，`V4-B` 有时会擦除残缺气泡重画。建议保持首屏底部呼吸余量或开启 `auto_gate=True`。
2. **满幅无留白底边接缝**：当前屏底边 25% 为满幅人物腿部（无留白）、下一屏顶部以纯色留白起头时，强行 28% 羽化叠拼会出现重影——仓库内置的 **`auto_gate=True`** 会自动识别底边留白率 `< 15%`，切换为 0% 重叠 + `112px` 纯色呼吸带过渡。
3. **数据集说明**：原始精选训练集属于 StarVeil AI 专有资产不对外公开，但仓库在 `configs/` 中公开了完整的 `ai-toolkit` 训练配置文件供复现研究。

---

## 开源协议与商用授权（Open-Core）

- **推理代码、拼接器、脚本与文档**：采用 **[Apache-2.0](LICENSE)** 开源协议，可自由二次开发与商用。
- **训练权重（`V4-A`、`V4-B` `.safetensors`）**：采用 **[CC-BY-NC-4.0](MODEL_LICENSE.md)** 协议（研究、同人、个人创作及非商业用途免费开放，需署名 StarVeil AI）。
- **需要商业授权 / 商业级云端一键连载？**  
  欢迎直接使用 **[StarVeil AI (starveilai.com)](https://starveilai.com)**（免显卡、原生商业授权、支持持久化 OC 角色库与多集连续漫画生成），或通过官网/GitHub Issue 联系商业 API 授权。
