# 可选双图比较

仅当 `variant_count=2` 且 `scoring=true`，先生成临时比较输入：

```sh
python3 -B scripts/create.py preview --plan "$WORK/plan.json" --manifest "$LIB" --history "$STATE/history.sqlite" --font "$FONT" --out "$WORK/preview"
```

向真实比较模型提供完整原材料、必要上下文和输出 `order` 所列的四张实际图片。每个请求稳定选择 AB 或 BA；每张先看 360px 预览，再看全图。GIF 比较实际结果的第一帧。按标签而非顺序归属分数，不附写手的私下解释、候选分数或其他轮次结论。

六维整数：`clarity` 一眼会意 0～20，`twist` 反转与句尾落点 0～25，`visual` 表情动作和分镜参与 0～20，`voice` 真人口语与共鸣 0～15，`share` 转发意愿预测 0～10，`specific` 原帖专属细节 0～10。只依据手机上能读到的笑点，不把预测写成实际表现，不奖励编造、伤害或反复套用摘要。不能因同梗扣分。

一次真实比较的私有 `verdict.json` 必须包含：

- `status` 为 `completed`，实际 `model`，`pair` 为预览命令返回的绑定值；更改成图后旧评分失效。
- 顶层必须有布尔值 `different_templates`。不同母版填 `true`；同母版（含仅镜像、裁切、改字或改布局）填 `false` 并在 `template_reason` 中给出具体视觉依据。仅笑点相同不算同母版。
- `A` 和 `B` 各含 `points`（上述六个键）、`reason`（中文具体得失）和 `reason_en`（对应英文）。
- 顶层 `reason`、`reason_en` 比较两图具体差别。总分相同才使用 `tie_break`（`A` 或 `B`），必须在理由中说明决胜点。

宿主按六项之和除以十，高分推荐，不设合格线。未比较不填分，评分失败不伪造完整结果。预览只为比较，不是独立审核，也不交付。

## 只有同母版时换一路

1. 宿主负责取得真实判定；脚本离线检查字段、分数和图片绑定，不验证模型服务身份。只有当前图对完整有效且明确判为 `false` 的比较，才可能在 `render` 返回 `incomplete` 和 `repair`。缺字段、旧图对、低分、平分或同梗都不授权换图。
2. 保持原请求和私有状态，只改 `repair.lane`。再运行 `candidates` 只会返回该路可用的其他母版。若 `repair.lookup=true`，先调整 `query` 再使用剩余一次查找。亲看至少三个不同候选，更新本路计划。另一路计划和成图固定，不向写手透露另一路文案或分数。
3. 换用新的预览目录，执行 `preview`，对新 `pair` 做一次实际比较，再用新判定 `render`。每个请求至多换一路一次，不增加原预算。不允许拿旧分数重新绑定、反复挑分或降级单图。没有 `repair`、候选不足、无剩余尝试或再次同母版时停止。
