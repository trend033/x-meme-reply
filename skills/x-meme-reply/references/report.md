# 交付边界

`render` 成功时交付目录只有 `report.md` 和实际 `A.png` 或 `A.gif`；请求两张时另有同格式的 `B`。报告用相对文件名引用图，含真实模式、尺寸、字节、摘要、图内文字和对译、两种语言的笑点说明。GIF 给出帧数、时长与 loop。评分关闭没有推荐；开启后报告两图各项点数、理由和胜出原因，不能只解释胜出图。

本地耗时只算实测。宿主可在私有计划 `minutes` 提供 `source`、`writing`、`comparison` 的实际分钟，没有记录就留空，双图并发区间取并集。内部 `complete()` 返回对象参照 [result.schema.json](result.schema.json)，不是额外交付的 JSON。

报告和图片禁止带源帖截图、账号、可识别个人信息、链接、认证资料、系统路径或调试信息。看候选时主动避开这些内容；敏感水印不要删改，换模板。文本过滤器只能辅助识别常见格式。源图、计划、预览、比较原始数据和历史均不进交付目录，不默认公开托管。使用完按宿主管理私有临时文件。

交付真实文件后才记历史。确认交付可观察时调用下列命令；比较模式同样附 `--verdict "$WORK/verdict.json"`。只保留匿名模板摘要、近似指纹、请求摘要、采用/落选状态及时间。相同请求幂等。不知道是否送达则停在 `ready_for_delivery`。记录失败不重复交付。

```sh
python3 -B scripts/create.py ack --plan "$WORK/plan.json" --manifest "$LIB" --history "$STATE/history.sqlite" --out "$OUT"
```
