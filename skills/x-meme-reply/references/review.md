# 可选双图比较

仅当 `variant_count=2` 且 `scoring=true`，先生成临时比较输入：

```sh
python3 -B scripts/create.py preview --plan "$WORK/plan.json" --manifest "$LIB" --history "$STATE/history.sqlite" --font "$FONT" --out "$WORK/preview"
```

向真实比较模型提供完整原材料、必要上下文和输出 `order` 所列的四张实际图片。每个请求稳定选择 AB 或 BA；每张先看 360px 预览，再看全图。GIF 比较实际结果的第一帧。按标签而非顺序归属分数，不附写手的私下解释、候选分数或其他轮次结论。

六维整数：`clarity` 一眼会意 0～20，`twist` 反转与句尾落点 0～25，`visual` 表情动作和分镜参与 0～20，`voice` 真人口语与共鸣 0～15，`share` 转发意愿预测 0～10，`specific` 原帖专属细节 0～10。只依据手机上能读到的笑点，不把预测写成实际表现，不奖励编造、伤害或反复套用摘要。不能因同梗扣分。

一次真实比较的私有 `verdict.json` 必须包含：

- `status` 为 `completed`，实际 `model`，`pair` 为预览命令返回的绑定值；更改成图后旧评分失效。
- `A` 和 `B` 各含 `points`（上述六个键）、`reason`（中文具体得失）和 `reason_en`（对应英文）。
- 顶层 `reason`、`reason_en` 比较两图具体差别。总分相同才使用 `tie_break`（`A` 或 `B`），必须在理由中说明决胜点。

宿主按六项之和除以十，高分推荐，不设合格线。未比较不填分，评分失败不伪造完整结果。预览只为比较，不是独立审核，也不交付。
