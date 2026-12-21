# 制作流程

Python 3.10+、Pillow 11.3.0、覆盖配文字形的粗体字体。宿主提供完整材料、图像输入和文件交付能力；脚本不请求网络、不加载账号、不调用线上模型。使用私有临时目录保存计划和中间文件。配置示意见 [config.example.json](config.example.json)，由宿主读取，不是可执行指令。模型名可替换。每次推理上限 900 秒，只有已确认结束的超时可原输入重试一次；认证、执行或读图失败停止。最多两个模型调用并发。

## 1. 选择模板

在技能目录运行，示例中 `WORK` 是新建的私有工作目录，`STATE` 是技能专用私有目录，`LIB` 是对应媒体的 `manifest.json`，`FONT` 为可用字体文件。不要把它们放进 Git 或交付目录。以随机、不含身份信息的 `request_id` 固定本次选择和顺序，重试不更换。

先在 `$WORK/plan.json` 写下配置和从完整输入提炼的场景词，不要把完整原文存入计划。示例：

```json
{
  "request_id": "fictional-unique-example",
  "language": "zh-CN",
  "query": "加班 老板 电脑 反转 打工 work_burnout",
  "media_mode": "static",
  "gif_ratio": 0.5,
  "variant_count": 1,
  "scoring": false
}
```

`language` 用 `zh-CN` 或 `en`，按明确要求或原帖语言选择。`media_mode` 为 `static`、`gif` 或 `mixed`。混合模式先用 `meme_runtime.choose_media(request_id, plan)` 确认实际类型，再从配置中选对应的 `local_library.static_manifest` 或 `gif_manifest`；失败不切换类型。图库不在安装目录时由用户选择，禁止扫描其他应用目录。

```sh
python3 -B scripts/create.py candidates --plan "$WORK/plan.json" --manifest "$LIB" --history "$STATE/history.sqlite"
```

按语言和技术资格过滤，结合场景、情绪、合适及不合适情境打分；中文文化偏好仅加 1.5 分，不足以替代相关性。每路从相关的前 60 张中抽最多 9 张：优先 5 张未用、2 张低频、2 张探索。频次惩罚为 `4 × log2(1 + 次数)`；48 小时内比较落选的模板优先让位。坏文件从池内补，少于三张则在剩余预算内改用更准确的场景词，不能随意取消限制。

先在整份清单中合并 `canonical_template_id`、`variant_of`、别名、来源和像素或动画序列的关联，包括多级引用、互指和不可用的中间记录，再按母版分池。最近 7 天或最近 300 张采用记录中任一命中即排除，历史频次和 48 小时落选降权也按母版计算。同角色或系列的 24 小时避让是另一条规则。静态图额外检查镜像和有限居中裁切，不保证识别所有变体。交付前再查本地历史；只有本技能交付后经 `ack` 确认的记录才计入。双图不评分时两张均计采用；评分时推荐图计采用，另一张计落选。首次使用为空历史。

## 2. 从原图规划

候选路径相对 `manifest.json` 所在目录。按 A/B 分开给创作者原始内容及本路候选。脚本只返回路径和简要标注，必须实际读取图像。GIF 用 `meme_runtime.first_frame(source, target)` 导出临时 PNG。把下列结构作为计划的 `variants` 字段；占位符须换成实际值，双图再加独立的 B。`compared` 为本路实际看过的至少三个不同 SHA-256；`selected` 必须在其中。

```json
{
  "A": {
    "compared": ["摘要一", "摘要二", "摘要三"],
    "selected": "摘要二",
    "fixed_confirmed": true,
    "fixed": "",
    "labels": [
      {"text":"老板说今天不加班", "box":[0.04,0.02,0.96,0.25]},
      {"text":"我赶紧替电脑打了卡", "box":[0.04,0.75,0.96,0.98]}
    ],
    "protect": ["不加班", "打了卡"],
    "translation": "The boss said no overtime, so I clocked my computer out first",
    "joke_zh": "把电脑当成最该下班的同事。",
    "joke_en": "The computer is treated like the coworker most in need of a break."
  }
}
```

`box` 按 `[左,上,右,下]` 用 0～1 的归一化坐标，必须按实际原图确定；每块可设 `max_lines`（默认 2）。`protect` 保护专名和短语，数字单位、常用词和英文词自动保全。新增粗体白字黑描边，在 360px 预览尺度按约 16px 最小字号测量。空间不足时明确失败，不静默裁切、重写或缩成难读小字。

中文若用独立数字或缩写标签，给 `preview`、`render` 和 `ack` 都加 `--source "$WORK/source.txt"`，内容为 UTF-8 原帖正文，保持一致。不能用检索词、候选标注或模型补写内容作证。原文只在本地读取，不写入结果。未提供原文时不能使用这类标签。

同一请求始终沿用相同的 `--history`、`request_id`、清单和模式。每路最多两次查找、两次内容尝试。首次查找和必要时更换场景词算查找；复用已有候选不算。若 `failure.correction` 为 `rewrite_label_only`，按 `lane` 和从 0 开始的 `index` 修改本路 `labels[index].text`，保留模板、区域和其余标签，更新相应对译。可选 `role` 为 `actor_label`、`object_label`、`top_text`、`bottom_text`、`setup` 或 `punchline`，其他值只显示 `label`。重试再失败时结合 `first_cause` 和本次 `failure` 说明原因，不能换请求绕开上限。

## 3. 渲染

普通模式不运行 `preview`。评分模式先遵循[比较说明](review.md)，再为下列命令添加 `--verdict "$WORK/verdict.json"`。`OUT` 必须是一个不存在的新目录。

```sh
python3 -B scripts/create.py render --plan "$WORK/plan.json" --manifest "$LIB" --history "$STATE/history.sqlite" --font "$FONT" --out "$OUT"
```

本地技术上限：15 MiB、宽高各 1280、350 帧、总像素 300M、140 秒。字幕层计算一次，真 GIF 保留帧序、每帧正时长和 loop；不拿静态海报替代。检查实际格式、解码、尺寸、时序与摘要，不做内容终审。模板、布局或评分失败不生成假结果，不自动把双图请求降级为单图；若只有一张可用，说明情况，由用户决定是否改为单图。
