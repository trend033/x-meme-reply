# 可选双图比较评分（默认关闭）

无独立成图后内容/视觉/排版审核，无 reviewer 阶段。评分仅在用户明确 scoring=true 且 variant_count=2 时执行，开启评分也不恢复终审。单图+评分校验报错；双图未齐保存 incomplete，不虚构另一图或分数。

comparator 用真实配置模型、low 参考档、300 秒预算，看同次完整原帖全文、全部源图和必要引用/背景/作者前提/限定条件、A/B 实际全图及实际 360px 预览、两张原模板身份。GIF 仅用实际输出第一帧 PNG 作比较图，不宣称全动画视觉审过。不给写手私下解释、预期分数或另一轮 verdict。最多一次真实比较加一次已结束超时的同输入重试，无评分门槛或刷分。

指令：只评价实际可见图字和原帖特定反差、一步包袱、自然口语、句尾落点及画面参与。分别给 A/B 0～10 分和简短真实理由、可见 setup/payoff；不同原模板是硬要求，同笑点允许，不检测创意重复、不因同笑点重做。较高分推荐；同分在同次输出明确决胜理由。不输出思维链。读不到图/输入缺失/执行失败写明确失败、分数与推荐 null。

comparison.json 记录实际 model/effort、status、scores[2]、reason、每图理由、winner（0/1）、tie_break_reason（同分必填）、输入顺序/hash、真实响应证据。非实际模型结果不能填数字。失败保存 error/status，不能把调用成功但缺分的响应当成比较完成。评分关闭 comparison=null、各 humor_score=null、recommended_variant=null。
