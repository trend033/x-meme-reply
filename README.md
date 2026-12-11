<p align="center"><img src="docs/assets/banner.svg" alt="X Meme Reply：一个链接，两张独立 meme，一份真实报告；仅制作不发布" width="100%"></p>

# X Meme Reply

**把一条 X 帖子链接，变成两张不同模板、不同笑点的完整 meme 回复素材。** 先完整读帖，再独立创作、实际审图和比较评分，最后交付双图与中英报告。所有结果保持 **未发布**。

[English](README.en.md) · [安装与使用](docs/getting-started.md) · [配置与排障](docs/configuration.md) · [Skill 入口](skills/x-meme-reply/SKILL.md) · [MIT 与素材权利](LICENSE)

## 它会交付什么

- A/B 两张独立完整 PNG，以及各自宽 360px 的手机预览。
- 基于实际图像的审核、真实 0～10 比较评分和推荐理由；缺模型就写未评分。
- `report.html`（离线内嵌双图）、`report.md`、`result.json`，含中英笑点、图字翻译、来源与实际耗时。
- 始终 `publish_performed=false`、`reply_url=null`。没有自动回帖、账号运营或默认发布授权。

<img src="docs/assets/workflow.svg" alt="完整读帖、独立A/B创作、全尺寸及360px审核、真实比较与报告的工作流，失败时停止" width="100%">

## 先看环境要求

这是 **agent skill 指令包**，安装不会自动获得 X 访问、模型账户或图片工具。推荐支持 SKILL.md 的 Codex 客户端/CLI，其他宿主需适配。需要：

| 能力 | 要求 |
| --- | --- |
| 原帖读取 | 只读连接器或浏览器，能展开全文及全部相关媒体；登录由用户在宿主中完成 |
| 图像制作 | 保留模板原图并准确排字，输出 PNG 与等比手机预览 |
| 视觉模型 | 实际接收全部图像；创作至少 medium，审核/比较 high 或有证据的等效档 |
| 隔离与交付 | 无工具推理调用、120秒取消能力、本地文件与图片附件 |

模型按角色自行映射，**项目不附模型服务，也不保证任何内部别名是公众可用模型**。可选本地图库只读；没有图库可查有适当使用权的在线模板。[详细能力与停止条件](docs/configuration.md)

## 三步开始

需要 Git 与 Python 3.9+。在你准备存放项目的位置执行；同名目录已存在时 Git 会拒绝覆盖，请换新的目录。

```sh
git clone https://github.com/trend033/x-meme-reply.git
cd x-meme-reply
python3 scripts/install.py
```

安装器将 `skills/x-meme-reply` 复制到 `${CODEX_HOME:-$HOME/.codex}/skills/x-meme-reply`，已有目标会停止，**不覆盖现有 skill**。其他支持该格式的宿主可指定已配置的技能根目录：

```sh
python3 scripts/install.py --skills-dir /path/to/your/skills
```

然后重启/新建宿主会话，按[配置教程](docs/configuration.md)确认角色与工具能力。把下面占位 URL 换成真实单帖链接：

```text
用 $x-meme-reply 根据 https://x.com/<author>/status/<numeric-id>
制作两张不同模板、不同笑点的完整 meme。图内用英文，报告给中英笑点。
实际审核全尺寸和360px预览，真实评分，保持未发布。
```

中文图内可改为“图内用简体中文”；不指定则跟随原帖主要语言。不要把示意 URL 当成可运行的帖子。

## 一眼看懂输入与交付

<img src="docs/assets/delivery.svg" alt="虚构咖啡帖子进入两个独立方案，交付双图与报告；评分未运行，示意不是实际模型测试" width="100%">

图中虚构内容仅解释文件与双方案关系，**不是 skill 实际成品、经典模板重绘、模型实测或发布截图**。仓库内[离线示例](examples/offline/README.md)诚实展示输入、未运行状态和空评分，不会用示意图假装通过审核。

完整流程、输出文件树、如何阅读三种报告见[使用教程](docs/getting-started.md)。遇到私密帖、缺媒体、缺模型、模板权利不明或无法取消推理时，按[排障说明](docs/configuration.md)停止并交付真实已做部分。

## 权限与素材

阅读用户指定链接、制作文件与向请求者交付属于本 skill 范围；发布到 X、公开上传或设置自动化需要单独流程与授权，本项目没有发布器。用户输入、截图和模型响应可能含隐私，默认保留本地，不提交 Git。

原创代码、文档与原创示意 SVG 采用 [MIT](LICENSE)。第三方模板/照片/水印/商标的权利归原权利人，MIT 不授予它们的使用权；下载公开图片不代表可自由再分发。使用前核实许可与适用规则，保留来源和水印。

## 验证范围

本项目的安装与结构检查可离线运行：

```sh
python3 scripts/check_repository.py
```

已验证文档本地链接、SVG 安全结构、隔离安装和拒绝覆盖行为。离线示例不访问 X、不调用模型、不制作或评分真实 meme；本仓库不声称已做真实浏览器与外部模型端到端实测。
