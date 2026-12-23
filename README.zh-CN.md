# ppt-image-deck

[English](README.md) | 简体中文

一种省心、快速、风格高度一致的基于图像生成模型的高质量 PPT 制作方案：先准备真实素材与逐页分镜文案，用图像生成模型端到端渲染整页幻灯片，逐页放大检查并把关键原图无损贴回，自动拼装带页码与演讲者备注的 PowerPoint 与 PDF。需要后期逐字修改文本框与形状时，还可以启动多个 Subagent（每页一个）对照像素坐标复刻成原生可编辑的 PowerPoint 文件。

## 效果示例

下面中英文两页均由 `ppt-image-deck` 从真实统计图与简短分镜脚本端到端生成，无需手动拖动文本框，即可保持统一的配色、留白与版面层级：

| 简体中文 | English |
|---|---|
| ![中文示例页](docs/showcase_zh.jpg) | ![英文示例页](docs/showcase_en.jpg) |

```text
分镜剧本 + @真实素材 → 封面定风格 → 端到端整页渲染
                                        ↓
                              逐页放大质检 + 原图贴回
                                        ↓
                               图片版 PPTX + PDF
                                        ↓ 可选进阶
                      多 Subagent 并行（每页一个）→ 原生文本框与形状
                                        ↓
                            渲染对比与叠图校对 → 可编辑版 PPTX
```

## 安装方式

支持作为 Agent Skill 直接安装到 Claude Code、Codex、Antigravity 等工具中。

使用 skills CLI 一键安装：

```sh
npx skills add Mor-Li/ppt-image-deck
```

或手动复制到你的本地技能目录（保持目录结构完整）：

```sh
mkdir -p ~/.agents/skills
dest="$HOME/.agents/skills/ppt-image-deck"
mkdir "$dest" && cp -R SKILL.md init_deck.py scripts templates references LICENSE "$dest/"
```

安装完成后，直接让 Agent 使用 `ppt-image-deck` 制作演示文稿即可。完整执行规范见 [SKILL.md](SKILL.md)。

## 环境配置

需要 Python 3.10+ 与 [uv](https://docs.astral.sh/uv/)。仅在导出 PDF 与可编辑版视觉对比时需要 Bash 以及 macOS 上的 Microsoft PowerPoint 或 LibreOffice。

| 环境变量 | 用途 | 默认值 |
|---|---|---|
| `OPENAI_API_KEY` | 图像生成接口密钥（从环境变量读取） | 调用生图接口时必填 |
| `OPENAI_BASE_URL` | 可信的 OpenAI 兼容 Images API 地址（含版本路径） | `https://api.openai.com/v1` |
| `PPT_IMAGE_MODEL` | 图像生成模型名 | `gpt-image-1` |
| `PPT_RENDERER` | PDF 导出引擎，可选 `powerpoint` 或 `libreoffice` | `auto`（macOS 优先 PowerPoint） |

**直连 OpenAI 官方接口时请显式设置 `PPT_IMAGE_MODEL`**。默认值仅为兼容仍提供 `gpt-image-1` 的中转服务，OpenAI 官方已下线 [GPT Image 1](https://developers.openai.com/api/docs/models/gpt-image-1) 与 [GPT Image 1.5](https://developers.openai.com/api/docs/models/gpt-image-1.5)，请在账号可用的图像模型中选择并配置：

```sh
# 请先在终端或密钥管理工具中配置 OPENAI_API_KEY
export OPENAI_BASE_URL="https://api.openai.com/v1"
export PPT_IMAGE_MODEL="gpt-image-2"
```

注意：发往接口的提示词与参考图会传输至所配地址，上传前请确认目标地址可信并先对敏感素材脱敏。本地干跑检查（`--dry-run`）、PPTX 拼装与可编辑版复刻均无需 API 密钥。

## 快速上手

从仓库或技能根目录初始化一个新的演示文稿工作区（默认强调色为靛蓝色，重复初始化会保留已有修改）：

```sh
python3 init_deck.py "$HOME/route-demo" --name route --title "A line through the city" \
  --accent-name "Deep Indigo" --accent-hex "#3B2F80"
cd "$HOME/route-demo"
uv sync
source .venv/bin/activate
python scripts/render_pages.py --dry-run
```

先编辑 `design.md`（分镜与大纲）和 `narration.md`（讲述稿），再把页面描述写入 `scripts/render_pages.py` 顶部的 `STYLE` 和 `PAGES` 常量，配置好 `OPENAI_API_KEY` 后依次执行：

```sh
python scripts/render_pages.py v01       # 先渲封面并检查 renders/v01.png 定画风
python scripts/render_pages.py           # 并行渲染其余页面（自动把封面作风格参考）
python scripts/zoom_check.py v01         # 切六块放大查错字
python scripts/zoom_check.py v02
python scripts/check_squish.py           # 检查文字是否横向压扁
python scripts/s1_rebuild_pptx.py        # 拼装带页码与演讲者备注的 route.pptx
bash scripts/s2_deck_to_pdf.sh           # 导出 route.pdf
```

要在页面里嵌入真实图表或照片，把裁好的原图放进 `assets/`，并在 `PAGES` 里引用（内页会自动把 `renders/v01.png` 作为 1 号风格参考图，列表里的素材依次排在 2 号及之后）：

```python
"v02": ("Title: Where the route bends. Place image 2 on the right.", ["@assets/map.png"]),
```

- `python scripts/render_pages.py v02 --preview`：在 `archive/` 下试渲预览，不覆盖正式页面
- `python scripts/render_pages.py v02 --force`：自动备份旧图到 `archive/prev_renders/` 后重渲该页

## 独立生图客户端

[scripts/gen_image.py](scripts/gen_image.py) 仅依赖 Python 标准库，无参考图时调用 `/images/generations`，带参考图时按顺序以 multipart `image[]` 调用 `/images/edits`：

```sh
python3 scripts/gen_image.py -p "An abstract river map" -o map.png
python3 scripts/gen_image.py -p "Use image 1 with the palette of image 2" \
  --ref map.png --ref renders/v01.png --model "$PPT_IMAGE_MODEL" -o study.png
```

## 进阶：多 Subagent 复刻原生可编辑 PPT

需要页面里的文字、卡片、线条全部可在 PowerPoint 中直接编辑时，可在图片版定稿后进入第二阶段：

```sh
python editable/tools/render.py v01 --init --pptx-only
```

可按每页一个 Subagent 的方式并行执行，对照渲染图精确像素坐标用 `python-pptx` 编写对应页面模块，再运行 `python editable/tools/render.py v01` 生成并排对比图、半透明叠图与差异图反复打磨，全部通过后执行 `python editable/tools/render.py --build` 合成原生可编辑 PPTX。

更多细节见 [并行复刻指南](references/editable-conversion.md)、[可编辑工具说明](templates/editable/README.md)、[风格预设](references/style-presets.md) 与 [踩坑清单](references/pitfalls.md)。如初始化时不需要可编辑工具包，可加 `--no-editable`。

## 测试与协议

在仓库根目录运行离线单元测试：

```sh
python3 -m unittest discover -s tests
```

本项目基于 [MIT License](LICENSE) 开源。
