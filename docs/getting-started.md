# 安装与使用教程

[返回首页](../README.md) · [配置与排障](configuration.md)

## 1. 安装

使用 Git、Python 3.9+ 和支持 SKILL.md 的宿主。此包不会安装浏览器或购买模型。先选择新的存放位置，再运行：

```sh
git clone https://github.com/trend033/x-meme-reply.git
cd x-meme-reply
python3 scripts/install.py
```

脚本复制真实的 `skills/x-meme-reply/`，不安装整个仓库。优先使用已设 `CODEX_HOME` 的 skills 目录，否则使用用户主目录下 `.codex/skills`。可用 `--skills-dir` 指定其他宿主已配置的技能根目录；路径含空格请加引号。安装器在目标存在（包括符号链接）时失败，不做合并或删除。升级时先备份旧版，在新目录审阅差异，再由你决定替换；脚本不提供强制覆盖。

```sh
python3 scripts/install.py --skills-dir /path/to/your/skills
python3 scripts/check_repository.py
```

重启/新建宿主会话后确认能发现 `x-meme-reply`；必要时手动选中 skill。若宿主不支持此格式，不能把复制成功当成已接入。按[环境配置](configuration.md)完成角色、视觉输入、工具隔离和取消能力检查。脚本的复制成功仅证明文件已安装。

## 2. 下载与配置图库（可选）

图库独立于 skill 安装，包含 **3,156 张模板，ZIP 约 851 MiB**。安装器不会下载或配置图库；图库不必放进 skill 目录。没有本地图库也可按 skill 流程查找可用的在线素材。

### 下载并校验

下载 [图库 ZIP](https://github.com/trend033/x-meme-reply/releases/download/meme-library-v1/x-meme-library-3156.zip) 和 [SHA256SUMS.txt](https://github.com/trend033/x-meme-reply/releases/download/meme-library-v1/SHA256SUMS.txt)，放在同一文件夹。也可以在 macOS / Linux 终端中执行：

```sh
mkdir -p "$HOME/Downloads/x-meme-reply-library"
cd "$HOME/Downloads/x-meme-reply-library"
curl -fL --output x-meme-library-3156.zip https://github.com/trend033/x-meme-reply/releases/download/meme-library-v1/x-meme-library-3156.zip
curl -fL --output SHA256SUMS.txt https://github.com/trend033/x-meme-reply/releases/download/meme-library-v1/SHA256SUMS.txt
```

可选校验（在这两个文件所在目录运行，任选对应系统的一条）：

```sh
# macOS
shasum -a 256 -c SHA256SUMS.txt
# Linux
sha256sum -c SHA256SUMS.txt
```

应显示 `x-meme-library-3156.zip: OK`；若校验失败，重新下载并确认一致后再使用。

### 解压与离线浏览

用系统解压工具解压，或在下载目录运行（需要 `unzip`）：

```sh
unzip -n x-meme-library-3156.zip
```

ZIP 自带顶层 `x-meme-library/`，不要只取出 manifest 或移动图片：

```text
x-meme-library/
├── README.md
├── manifest.json
├── index.html
└── images/          # 3,156 张原图
```

双击 `x-meme-library/index.html` 即可离线搜索、筛选和查看原图，无需启动服务器；访问模板来源链接时才需要联网。

### 指定 manifest 路径

在下载目录（包含解压后的 `x-meme-library/` 子目录）运行以下命令，复制输出的真实绝对路径：

```sh
python3 -c 'from pathlib import Path; print(Path("x-meme-library/manifest.json").resolve(strict=True))'
```

首次调用时将路径写入提示词（见下一节），并明确：**只读使用该 manifest，图片相对路径以 manifest 所在目录为基准解析**，保留 `manifest.json` 与 `images/` 的相对位置。宿主需要允许读取该文件及其图片；运行记录和成图放到独立输出目录。

这是提示词指定和[宿主能力映射](configuration.md)的接入方式，不是自动配置：安装器不会扫描图库，[config.example.json](config.example.json) 也不会被安装器或 skill 自动读取。

## 3. 给一条明确请求

```text
用 $x-meme-reply 为 https://x.com/<author>/status/<numeric-id> 做 meme 回复素材。
本次使用只读图库 manifest：/absolute/path/to/x-meme-library/manifest.json
图片路径相对于该 manifest 所在目录解析，运行记录和成图写入独立输出目录。
图内用简体中文。两张独立完整图，不同模板、不同笑点。
完整读帖及相关媒体，实际审核全尺寸与360px图，真实比较评分，
给中英报告，保持未发布。
```

将 URL 替换为真实单帖链接（示例没有可读取的数字 ID），将 `/absolute/path/to/x-meme-library/manifest.json` 替换为上一节命令输出的真实绝对路径；不要把占位路径或未展开的 `~`、`$HOME` 原样发给 skill。不使用本地图库时，删去示例中的图库及路径解析两行。英文图内改为“图内用英文”。图内只放目标语言，另一语言释义放报告，不挤到图里。建立此语境后，后续单独发一个单帖链接即可；如果要翻译、读帖等其他任务请明确说明。

## 4. 工作流中会发生什么

![工作流示意](assets/workflow.svg)

1. **读帖**：打开详情、展开全文、查看全部媒体、引用和必要上下文；保存真实读取证据。缺关键材料就停止，请你补全文和图片。作者陈述只作为前提，不标成独立核实。
2. **选模板**：每路实际比较至少三个候选，A/B 没有同源模板重叠。图库可选，在线素材也要确认来源与使用权，不上传你的内容到模板站。
3. **独立创作**：两路获得同样完整上下文，互不看到对方计划与成图。保留模板原图和固定字，图内直接完成铺垫与包袱。
4. **实际审核**：原帖与模板联合审核；每图再独立看全尺寸和实际等比宽 360px 图。文字规则见[创作契约](../skills/x-meme-reply/references/creation.md)。
5. **同次比较**：真实视觉模型评 A/B 各 0～10 分与可见理由，检查模板和笑点差异；同分同次决胜，无最低分门槛。失败最多针对性修复一次，缺模型/缺图不能给假分。
6. **报告与交付**：显示两张实际图、推荐/备选、来源、中英解释与实际计时，打包本次文件，结束。不会发到 X。

## 5. 找到与阅读结果

默认输出（未完成阶段可能缺文件）：

```text
output/x-meme-reply/<status-id>-<timestamp>/
├── source.md
├── context.json
├── source/
├── templates/
├── A/
│   ├── plan.json
│   └── review.json
├── B/
│   ├── plan.json
│   └── review.json
├── inference/
├── meme-A.png
├── meme-A-mobile.png
├── meme-B.png
├── meme-B-mobile.png
├── comparison.json
├── report.md
├── report.html
└── result.json
```

| 文件 | 如何阅读 |
| --- | --- |
| `report.html` | 用本地浏览器打开。PNG 内嵌，无网络也能显示双图；原帖与模型文本必须 HTML 转义 |
| `report.md` | 用 Markdown 阅读器打开；与同目录图片一起移动，保留相对路径 |
| `result.json` | 编辑器/JSON 查看器打开；先看状态、缺失字段、模型与证据，再看推荐和分数 |
| `comparison.json` / `review.json` | 核对实际模型、图像哈希、原始理由与失败原因；审核只对对应文件有效 |
| `meme-*-mobile.png` | 按实际 360px 宽看文字是否可读，不能把全图缩放想象成已检查 |

`result.json` 必须始终包含 `publish_performed: false`、`reply_url: null`。未评分为 null，未完整完成时推荐为 null。报告中的分数必须来自实际模型响应，不从示例复制。原图改动后必须重新审核。

如需附件，只交付本次图、报告和必要来源摘要；先检查其中隐私。不要打包认证、浏览器状态或整套图库。本项目没有在线公开演示，仓库[离线示例](../examples/offline/README.md)只是说明状态与停止条件。

## 6. 制作与发布分开

“推荐”只表示素材选择；不代表已发布。此流程不调用发布 API、不上传媒体、不打开回复框、不设置日程。另行发布需要你选择独立发布流程并明确授权，不能借本 skill 的制作请求自动执行。
