# 配置与故障处理

复制 [config.example.json](config.example.json)，示例使用官方模型 ID `gpt-5.4`，可改为自己账户可用、支持图片输入和所选推理档位的官方模型 ID；这是宿主适配器配置示例，不自动加载、不含认证。Python 3.10+、Pillow==11.3.0 用于本地机械工具。

默认 media_mode=static、gif_ratio=0.5、variant_count=1、scoring=false。gif 为纯动画，mixed 在 request_id 上稳定选择一次，重试不重抽、GIF失败不回退。需要双图设 variant_count=2；仍不评分。比较还需 scoring=true；单图评分无比较意义，配置拒绝。双图原模板身份不同，允许同笑点。

creator/layout/background/reporter/comparator 皆可配置为账户实际支持的官方模型。示例统一使用 `gpt-5.4`、effort `low`，支持文本与图片输入、文本输出及推理；成图仍由宿主排字与本地素材完成。官方依据：[GPT-5.4 模型说明](https://developers.openai.com/api/docs/models/gpt-5.4)（含模型 ID、输入模态与支持的 reasoning.effort）；[可直接阅读的 Markdown 版本](https://developers.openai.com/api/docs/models/gpt-5.4.md)。模型权限取决于自己的账户。没有 reviewer。每次 300秒，确认旧请求结束的超时可同输入重试一次，其他执行错误停止。内容和模板查找每路各最多两次，全任务模型最多两并发。没有独立成图后内容/视觉/排版审核；可选评分不恢复它。

schema、详细执行与结果契约随安装一同提供，见 [执行参考](../skills/x-meme-reply/references/execution.md)、[配置 schema](../skills/x-meme-reply/references/config.schema.json)、[结果 schema](../skills/x-meme-reply/references/result.schema.json)。

local_library.static_manifest/gif_manifest 指向各自解压目录 library/manifest.json。相对素材 path 以 manifest 目录为准，必须在包内。不要指向任何生产 ledger 或认证目录。

| 情况 | 行为 |
| --- | --- |
| 单图开启评分 | 配置校验错误，不虚构 B |
| 双图不评分 | 实际交两图，分数/推荐 null |
| 比较超时/缺分/缺理由 | incomplete，比较失败保留，未得分不补造 |
| GIF 单帧/非正时长/超资源 | 不可用或失败，不回退静态 |
| 原帖关键媒体缺失 | 停止并请求材料，不用摘要代替 |
| 模型无图像输入或不能取消 | 说明能力缺口，停止相应阶段 |

本地技术界限：350帧、15MiB、1280宽高、300M像素、140秒；不是 X 官方上限。23条GIF非正时长、另5条资源超限，库存2000与技术可用1972不同。所有素材权利另行核对，技术检查不授予发布许可。
