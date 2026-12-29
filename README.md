<p align="center"><img src="docs/assets/cover-meme.png" alt="我是来搞笑的：一本正经的橘猫举着尖叫鸡" width="100%"></p>

# meme评论大师 skill

## 安装与使用

支持 `static`、真多帧 `gif`、按比例稳定选择的 `mixed` 三模式。默认静态单图、不评分、无成图后独立审核；可选双图，双图评分另行开启。双图允许同笑点，但原模板不同。

中文可用单字标签，独立数字或缩写须有原文依据。双图按母版分池和去重。开启评分时，宿主须提供 `different_templates` 布尔判定；仅明确同母版时，才可在原预算内[换一路并重新比较](skills/x-meme-reply/references/review.md)。

输入一条指定帖子或直接提供材料。新版按语义和场景轮换模板，优先用动作、表情讲反转，按实际字宽保护词组和数字单位。双图可选手机预览优先的六维比较。**只交付成图和一份中英 `report.md`**，不找帖子、不操作账号。见[制作命令](skills/x-meme-reply/references/execution.md)。

随技能安装 5,156 条模板的[场景索引](skills/x-meme-reply/assets/features.json)。[公开图库](https://github.com/trend033/x-meme-reply/releases/tag/meme-library-v1)含 3,156 静态图和 2,000 GIF，技术可用分别为 2,802 和 1,972。按[下载和导入说明](docs/getting-started.md)校验并导入所需分包，不把原图、个人配置或历史提交到 Git。技术可用不等于版权授权。

```sh
git clone https://github.com/trend033/x-meme-reply.git
cd x-meme-reply
python3 scripts/install.py
```

[安装与使用教程](docs/getting-started.md) · [配置与排障](docs/configuration.md) · [Skill 入口](skills/x-meme-reply/SKILL.md) · [English](README.en.md)

## 用一段提示词让 Codex 安装和使用

将下面这段话复制到本机 Codex：

```text
请在我的电脑上安装并配置 x-meme-reply，让我之后发一个 X 帖子链接就能制作 meme。仓库：https://github.com/trend033/x-meme-reply

1. 在合适的本地目录克隆仓库；如已有仓库，先检查工作区并用 git pull --ff-only 更新，保留我的本地改动。先读 README.md、docs/getting-started.md、docs/configuration.md、skills/x-meme-reply/SKILL.md 和 data/ 下的图库版本索引，按最新文档完成实际安装。

2. 检查 Python 3.10+，在项目虚拟环境中安装 Pillow==11.3.0，用该环境执行 scripts/install.py。技能目录使用本机实际配置，默认是 ${CODEX_HOME:-$HOME/.codex}/skills。已有同名技能若为最新版则复用；需要更新时，先检查差异，把旧目录完整备份到技能目录之外，再安装新版并保留个人配置。后续机械脚本都使用这个虚拟环境的 Python。

3. 下载新版完整图库，包括静态包和全部 GIF 分片。以版本索引中的 URL、文件大小和 SHA256 为准，下载前告知总大小并检查下载及解压所需磁盘空间。使用支持断点续传和失败重试的方式，已下载的包先校验再复用。下载任务后台运行，以不超过 30 秒的间隔检查实际进度，并主动在对话中汇报：当前文件、已下载/总大小、总进度百分比、速度和预计剩余时间；进度必须来自实际数据，无法估计剩余时间就如实说明。下载无进展、重试、单个文件完成和全部完成时也要汇报。校验和解压耗时较长时，同样每 30 秒报告当前阶段。

4. 用 scripts/import_library.py 分别导入 static 和 gif 到两个不存在的新目录，核对返回的分包数、库存和技术可用数。各分片是独立 ZIP，不拼接、不覆盖已有素材。不要导入旧版 ZIP。

5. 从 docs/config.example.json 创建本地配置，把 local_library.static_manifest 和 local_library.gif_manifest 填成实际 manifest 的绝对路径。默认 media_mode=static、variant_count=1、scoring=false，保留 GIF 和 mixed 模式可用。模型角色使用本机实际可用且支持图片输入的模型与推理档位；核对只读读帖、查看完整源图、排字和交付实际图片附件的能力。此配置不会自动加载，后续制作指令中要显式要求读取它。缺少能力或校验失败时，准确报告阻塞点与已完成步骤。

6. 完成后告知校验结果，给出三条可直接复制的使用提示词：默认静态单图、media_mode=gif、media_mode=mixed 且 gif_ratio=0.4。帖子链接和本机路径留作占位符。若需要重启会话才能发现技能，明确说明。

7. 如果我已提供帖子链接，在技能可用后直接制作；否则安装完成后请我发一条 X 帖子链接。制作时读取完整原帖及全部源图，默认生成一张图，图内简体中文，附中英笑点说明和实际图片文件；仅制作与交付，不发布、不自动回帖。只有实际安装、下载、校验和能力检查完成后，才报告相应步骤成功。
```

## 做了一个搞笑meme评论的 skill，3 天就 1.2K 点赞。

预计10 来天能有万赞

现在免费开源


每天都是坏消息满天飞，只要看了，不可避免，心里都充斥着很多负面情绪，并且还不自知，没有察觉到。

在这个严肃世界，悲观世界里，很多人每天都活在**焦虑**中， 需要一点幽默的调料。

我们简中区都太紧张焦虑了

内容不是搞钱 就是薅羊毛 就是股票 加密大饼

我想做点不一样的，给大家紧张的生活带来一点**乐子** 

这个 meme skill 是这样的思路出发点：在了解到足够上下文的情况下，ai的 **幽默细胞** 不比人差。

meme 图让大家能噗嗤一笑，会心一笑，那就够了。至于赚不赚钱，能不能涨粉，先放一边，无用之用。

做了一段时间，好评如潮，原贴作者不少都会点赞，会心一笑，一些还是万粉，几十万+粉作者。


一般 点赞与浏览数之比= 1%左右，最高到 5%，很多都是榜一最高赞评论.

而且这个 skill 不仅适配中文，我跑去英文区meme图评论，点赞比的数据更高，可能是老外的 meme 文化更盛，本来就起源于国外。

因为视觉表达永远比文字表达更有冲击力，才会想到用图来评论。

几天时间上千赞，相对于我这可怜的粉丝数，已经算是很 **夸张** 了。

可惜现在已经不算回复的 impressions 了，不然很快就能有创作收益。

## 作者回赞或回复比例非常高

说实话，我都惊呆了。

细思一下，meme 图其实是以幽默的态度，在回应作者用心编辑的帖文。

用 agent skill 制作一张 meme 图要耗时 5 分钟左右，要检索当下语境和行业知识，也要理解作者背景。作者能回赞，也在情理之中。

meme图得到颖学大师回关~

<a href="图片/cases-2026-12-29/follow-back-zengying.png"><img src="图片/cases-2026-12-29/follow-back-zengying.png" alt="曾颖（@zengying1107）回关通知与账号卡片的原始截图" width="100%"></a>

## 真实案例 

**两周获得 4.2K 点赞，而我只有 200 多粉丝。**

<a href="图片/cases-2026-12-25/account-analytics-two-weeks-4-2k-likes.png"><img src="图片/cases-2026-12-25/account-analytics-two-weeks-4-2k-likes.png" alt="两周账号数据：4.2K 点赞、279 位粉丝" width="100%"></a>

话不多说，上图最真实。账号互动反馈按截图中的粉丝数从高到低排列，从左到右、从上到下阅读。同一账号展示较新的截图，粗红色手绘框标出作者回评与称赞，点击可查看完整截图。

| 账号互动反馈 | 账号互动反馈 |
| :---: | :---: |
| **外汇交易员 · 409K 粉丝**<br><a href="图片/reply-like-fxtrader.png"><img src="图片/reply-like-fxtrader.png" alt="外汇交易员 · 409K 粉丝的互动反馈截图" width="440"></a> | **硅谷王川 Chuan · 192.7K 粉丝**<br><a href="图片/feedback-2026-12-14/Xnip2026-12-14_09-40-41.png"><img src="图片/feedback-2026-12-14/Xnip2026-12-14_09-40-41.png" alt="硅谷王川 Chuan · 192.7K 粉丝的互动反馈截图" width="440"></a> |
| **AB Kuai.Dong · 158K 粉丝**<br><a href="图片/feedback-2026-12-14/Xnip2026-12-14_09-37-59.png"><img src="图片/feedback-2026-12-14/Xnip2026-12-14_09-37-59.png" alt="AB Kuai.Dong · 158K 粉丝的互动反馈截图" width="440"></a> | **Leto Bao · 95.1K 粉丝**<br><a href="图片/cases-2026-12-16/reply-like-leto-bao.png"><img src="图片/cases-2026-12-16/reply-like-leto-bao.png" alt="Leto Bao · 95.1K 粉丝的互动反馈截图" width="440"></a> |
| **OoEli.eth · 87.4K 粉丝**<br><a href="图片/cases-2026-12-17/reply-feedback-ooeli-eth-highlighted.png"><img src="图片/cases-2026-12-17/reply-feedback-ooeli-eth-highlighted.png" alt="OoEli.eth · 87.4K 粉丝的互动反馈截图" width="440"></a> | **Clare Chen · 82.2K 粉丝**<br><a href="图片/feedback-2026-12-14/Xnip2026-12-14_09-37-08.png"><img src="图片/feedback-2026-12-14/Xnip2026-12-14_09-37-08.png" alt="Clare Chen · 82.2K 粉丝的互动反馈截图" width="440"></a> |
| **蓝狐 · 75.3K 粉丝**<br><a href="图片/feedback-2026-12-14/Xnip2026-12-14_09-41-32.png"><img src="图片/feedback-2026-12-14/Xnip2026-12-14_09-41-32.png" alt="蓝狐 · 75.3K 粉丝的互动反馈截图" width="440"></a> | **Annie 所长 · 72.5K 粉丝**<br><a href="图片/cases-2026-12-17/reply-like-web3annie.png"><img src="图片/cases-2026-12-17/reply-like-web3annie.png" alt="Annie 所长 · 72.5K 粉丝的互动反馈截图" width="440"></a> |
| **拖拉机 · 59.8K 粉丝**<br><a href="图片/cases-2026-12-15/reply-like-tuolaji.png"><img src="图片/cases-2026-12-15/reply-like-tuolaji.png" alt="拖拉机 · 59.8K 粉丝的互动反馈截图" width="440"></a> | **王长富 · 58.3K 粉丝**<br><a href="图片/cases-2026-12-17/reply-like-wangchangfu.png"><img src="图片/cases-2026-12-17/reply-like-wangchangfu.png" alt="王长富 · 58.3K 粉丝的互动反馈截图" width="440"></a> |
| **Kyle Anthony Miller · 41K 粉丝**<br><a href="图片/Xnip2026-12-10_10-06-50.png"><img src="图片/Xnip2026-12-10_10-06-50.png" alt="Kyle Anthony Miller · 41K 粉丝的互动反馈截图" width="440"></a> | **Captain Kent · 37.3K 粉丝**<br><a href="图片/cases-2026-12-23/reply-feedback-captain-kent.png"><img src="图片/cases-2026-12-23/reply-feedback-captain-kent.png" alt="Captain Kent · 37.3K 粉丝的互动反馈截图" width="440"></a> |
| **美研芒格君 · 36.2K 粉丝**<br><a href="图片/feedback-2026-12-14/Xnip2026-12-14_09-43-43-highlighted.png"><img src="图片/feedback-2026-12-14/Xnip2026-12-14_09-43-43-highlighted.png" alt="美研芒格君 · 36.2K 粉丝的互动反馈截图" width="440"></a> | **WquGuru · 31.7K 粉丝**<br><a href="图片/cases-2026-12-21/reply-like-wquguru.png"><img src="图片/cases-2026-12-21/reply-like-wquguru.png" alt="WquGuru · 31.7K 粉丝的互动反馈截图" width="440"></a> |
| **实践哥 Li · 30.4K 粉丝**<br><a href="图片/cases-2026-12-16/reply-like-minlibuilds.png"><img src="图片/cases-2026-12-16/reply-like-minlibuilds.png" alt="实践哥 Li · 30.4K 粉丝的互动反馈截图" width="440"></a> | **段闲云 · 28.5K 粉丝**<br><a href="图片/cases-2026-12-16/reply-like-interestxy.png"><img src="图片/cases-2026-12-16/reply-like-interestxy.png" alt="段闲云 · 28.5K 粉丝的互动反馈截图" width="440"></a> |
| **Ace from Money or Life 美股频道 · 27.4K 粉丝**<br><a href="图片/cases-2026-12-22/reply-like-money-or-life-x.png"><img src="图片/cases-2026-12-22/reply-like-money-or-life-x.png" alt="Ace from Money or Life 美股频道 · 27.4K 粉丝的互动反馈截图" width="440"></a> | **李非二 · 22.3K 粉丝**<br><a href="图片/cases-2026-12-15/reply-like-li9292.png"><img src="图片/cases-2026-12-15/reply-like-li9292.png" alt="李非二 · 22.3K 粉丝的互动反馈截图" width="440"></a> |
| **1024 · 20K 粉丝**<br><a href="图片/cases-2026-12-15/reply-like-1024.png"><img src="图片/cases-2026-12-15/reply-like-1024.png" alt="1024 · 20K 粉丝的互动反馈截图" width="440"></a> | **seekinganythingbutalpha · 17.6K 粉丝**<br><a href="图片/feedback-2026-12-14/Xnip2026-12-14_09-42-14.png"><img src="图片/feedback-2026-12-14/Xnip2026-12-14_09-42-14.png" alt="seekinganythingbutalpha · 17.6K 粉丝的互动反馈截图" width="440"></a> |
| **UFO Dr.U · 17.3K 粉丝**<br><a href="图片/cases-2026-12-16/reply-feedback-ufo-dr-u-highlighted.png"><img src="图片/cases-2026-12-16/reply-feedback-ufo-dr-u-highlighted.png" alt="UFO Dr.U · 17.3K 粉丝的互动反馈截图" width="440"></a> | **圣克鲁斯下小雪 · 16.6K 粉丝**<br><a href="图片/cases-2026-12-15/reply-like-santacruzsnow.png"><img src="图片/cases-2026-12-15/reply-like-santacruzsnow.png" alt="圣克鲁斯下小雪 · 16.6K 粉丝的互动反馈截图" width="440"></a> |
| **Mcfly · 15.9K 粉丝**<br><a href="图片/feedback-2026-12-14/Xnip2026-12-14_09-37-52.png"><img src="图片/feedback-2026-12-14/Xnip2026-12-14_09-37-52.png" alt="Mcfly · 15.9K 粉丝的互动反馈截图" width="440"></a> | **程序员大熊 · 15.7K 粉丝**<br><a href="图片/cases-2026-12-16/reply-like-xiongchun007.png"><img src="图片/cases-2026-12-16/reply-like-xiongchun007.png" alt="程序员大熊 · 15.7K 粉丝的互动反馈截图" width="440"></a> |
| **香港万佬 · 15.2K 粉丝**<br><a href="图片/cases-2026-12-16/reply-like-yinhongyanma.png"><img src="图片/cases-2026-12-16/reply-like-yinhongyanma.png" alt="香港万佬 · 15.2K 粉丝的互动反馈截图" width="440"></a> | **0x橙学炒币 · 13.5K 粉丝**<br><a href="图片/cases-2026-12-15/reply-like-0x-orange-highlighted.png"><img src="图片/cases-2026-12-15/reply-like-0x-orange-highlighted.png" alt="0x橙学炒币 · 13.5K 粉丝的互动反馈截图" width="440"></a> |
| **孙洛安 · 13.5K 粉丝**<br><a href="图片/cases-2026-12-17/reply-like-luoan-sun.png"><img src="图片/cases-2026-12-17/reply-like-luoan-sun.png" alt="孙洛安 · 13.5K 粉丝的互动反馈截图" width="440"></a> | **oil-oil · 13.4K 粉丝**<br><a href="图片/feedback-2026-12-14/Xnip2026-12-14_09-36-57.png"><img src="图片/feedback-2026-12-14/Xnip2026-12-14_09-36-57.png" alt="oil-oil · 13.4K 粉丝的互动反馈截图" width="440"></a> |
| **KC · 11.6K 粉丝**<br><a href="图片/cases-2026-12-15/reply-like-kc.png"><img src="图片/cases-2026-12-15/reply-like-kc.png" alt="KC · 11.6K 粉丝的互动反馈截图" width="440"></a> | **NoaX · 10.8K 粉丝**<br><a href="图片/cases-2026-12-16/reply-like-noax.png"><img src="图片/cases-2026-12-16/reply-like-noax.png" alt="NoaX · 10.8K 粉丝的互动反馈截图" width="440"></a> |
| **Linguan · 10.6K 粉丝**<br><a href="图片/cases-2026-12-21/reply-like-linguanus.png"><img src="图片/cases-2026-12-21/reply-like-linguanus.png" alt="Linguan · 10.6K 粉丝的互动反馈截图" width="440"></a> | **VICTOTY · 8,924 粉丝**<br><a href="图片/Xnip2026-12-10_10-07-45-highlighted.png"><img src="图片/Xnip2026-12-10_10-07-45-highlighted.png" alt="VICTOTY · 8,924 粉丝的互动反馈截图" width="440"></a> |
| **灰太极 · Grey Dao · 6,572 粉丝**<br><a href="图片/feedback-2026-12-14/Xnip2026-12-14_09-36-42-highlighted.png"><img src="图片/feedback-2026-12-14/Xnip2026-12-14_09-36-42-highlighted.png" alt="灰太极 · Grey Dao · 6,572 粉丝的互动反馈截图" width="440"></a> | **FN · 5,253 粉丝**<br><a href="图片/feedback-2026-12-14/Xnip2026-12-14_09-40-18.png"><img src="图片/feedback-2026-12-14/Xnip2026-12-14_09-40-18.png" alt="FN · 5,253 粉丝的互动反馈截图" width="440"></a> |
| **Gelen · 4,324 粉丝**<br><a href="图片/cases-2026-12-17/reply-like-gelen5-young.png"><img src="图片/cases-2026-12-17/reply-like-gelen5-young.png" alt="Gelen · 4,324 粉丝的互动反馈截图" width="440"></a> | **Sloane姐 · 4,026 粉丝**<br><a href="图片/Xnip2026-12-10_10-07-33-highlighted.png"><img src="图片/Xnip2026-12-10_10-07-33-highlighted.png" alt="Sloane姐 · 4,026 粉丝的互动反馈截图" width="440"></a> |

也收到了很多“哈哈哈”好评：“太形象了”“这个图太搞笑了吧”“笑死我了”。下面是大家的直接回评：

| 作者回评 | 作者回评 |
| :---: | :---: |
| **@newbullnew**<br>“笑死我了 哈哈哈” · 回评<br><a href="图片/cases-2026-12-17/reply-feedback-newbullnew-highlighted.png"><img src="图片/cases-2026-12-17/reply-feedback-newbullnew-highlighted.png" alt="@newbullnew 回评“笑死我了 哈哈哈”的截图" width="440"></a> | **@forsuitsl**<br>“哈哈哈哈哈 这图都是哪搞的” · 回评<br><a href="图片/cases-2026-12-23/reply-feedback-forsuitsl-dec23.png"><img src="图片/cases-2026-12-23/reply-feedback-forsuitsl-dec23.png" alt="@forsuitsl 回评“哈哈哈哈哈 这图都是哪搞的”的截图" width="440"></a> |
| **@yexingke**<br>“哈哈哈没得挑” · 回评<br><a href="图片/cases-2026-12-23/reply-feedback-dongnan-yeyexingke.png"><img src="图片/cases-2026-12-23/reply-feedback-dongnan-yeyexingke.png" alt="@yexingke 回评“哈哈哈没得挑”的截图" width="440"></a> | **@d_dave8964**<br>“哈哈哈哈哈哈哈哈哈哈！” · 回评<br><a href="图片/cases-2026-12-23/reply-feedback-dave8964.png"><img src="图片/cases-2026-12-23/reply-feedback-dave8964.png" alt="@d_dave8964 回评“哈哈哈哈哈哈哈哈哈哈！”的截图" width="440"></a> |
| **@nmyx888**<br>“哈哈哈哈哈哈哈” · 回评<br><a href="图片/cases-2026-12-23/reply-feedback-pop-corn.png"><img src="图片/cases-2026-12-23/reply-feedback-pop-corn.png" alt="@nmyx888 回评“哈哈哈哈哈哈哈”的截图" width="440"></a> | **@zdz4vr**<br>“这个图太搞笑了吧” · 回评<br><a href="图片/cases-2026-12-23/reply-feedback-zhang-duoyu.png"><img src="图片/cases-2026-12-23/reply-feedback-zhang-duoyu.png" alt="@zdz4vr 回评“这个图太搞笑了吧”的截图" width="440"></a> |
| **@XDniwei**<br>“太形象了” · 回评<br><a href="图片/cases-2026-12-23/reply-feedback-quincy.png"><img src="图片/cases-2026-12-23/reply-feedback-quincy.png" alt="@XDniwei 回评“太形象了”的截图" width="440"></a> | **@ufobtc27**<br>“哈哈哈” · 回评<br><a href="图片/cases-2026-12-23/reply-feedback-ufo-dru-dec22.png"><img src="图片/cases-2026-12-23/reply-feedback-ufo-dru-dec22.png" alt="@ufobtc27 回评“哈哈哈”的截图" width="440"></a> |
| **@kazegogogo**<br>“哈哈哈哈” · 回评<br><a href="图片/cases-2026-12-23/reply-feedback-kaze.png"><img src="图片/cases-2026-12-23/reply-feedback-kaze.png" alt="@kazegogogo 回评“哈哈哈哈”的截图" width="440"></a> | **@Aurora0x3f**<br>“我绷不住了哈哈哈” · 回评<br><a href="图片/cases-2026-12-24/reply-feedback-aurora0x3f.png"><img src="图片/cases-2026-12-24/reply-feedback-aurora0x3f.png" alt="@Aurora0x3f 回评“我绷不住了哈哈哈”的截图" width="440"></a> |
| **红鱼、SYQ、Kxians、车圈Tony**<br>“你这图🤣；哈哈哈哈，这个太抽象了”<br><a href="图片/cases-2026-12-25/reply-feedback-hongyu-syq-kxians-tony.png"><img src="图片/cases-2026-12-25/reply-feedback-hongyu-syq-kxians-tony.png" alt="红鱼、SYQ、Kxians、车圈Tony回评“你这图🤣；哈哈哈哈，这个太抽象了”的原始截图" width="440"></a> | **@Q902751453852**<br>“笑死我了”<br><a href="图片/cases-2026-12-25/reply-feedback-q902751453852.png"><img src="图片/cases-2026-12-25/reply-feedback-q902751453852.png" alt="@Q902751453852回评“笑死我了”的原始截图" width="440"></a> |
| **yhooo（薄肌版） · @disdorqin**<br>“没绷住”<br><a href="图片/cases-2026-12-29/reply-feedback-disdorqin.png"><img src="图片/cases-2026-12-29/reply-feedback-disdorqin.png" alt="yhooo（薄肌版）（@disdorqin）回评“没绷住”的原始截图" width="440"></a> | **曼达洛人 · @MacArray**<br>“哈哈 远程唤醒了”<br><a href="图片/cases-2026-12-29/reply-feedback-macarray.png"><img src="图片/cases-2026-12-29/reply-feedback-macarray.png" alt="曼达洛人（@MacArray）回评“哈哈 远程唤醒了”的原始截图" width="440"></a> |
| **秋人儿 · @1007034663Cc**<br>“气笑了”<br><a href="图片/cases-2026-12-29/reply-feedback-1007034663cc.png"><img src="图片/cases-2026-12-29/reply-feedback-1007034663cc.png" alt="秋人儿（@1007034663Cc）回评“气笑了”的原始截图" width="440"></a> | [查看更多回评案例](docs/gallery.md) |

多条 meme 回复持续收到点赞，下面是集中点赞通知：

<a href="图片/cases-2026-12-25/reply-like-notifications-overview.png"><img src="图片/cases-2026-12-25/reply-like-notifications-overview.png" alt="多条 meme 回复收到点赞的完整通知截图" width="600"></a>

<details>
<summary>查看作者回评与称赞（红框标注拼图）</summary>

粗红色手绘框标出了作者的回评与称赞。

[![作者回评与称赞，粗红框标出回复内容](图片/feedback-grid-2026-12-15-2-highlighted.png)](图片/feedback-grid-2026-12-15-2-highlighted.png)

[![作者回评与称赞，粗红框标出回复内容](图片/feedback-grid-2026-12-15-4-highlighted.png)](图片/feedback-grid-2026-12-15-4-highlighted.png)

[![作者回评与称赞，粗红框标出回复内容](图片/feedback-grid-2026-12-15-5-highlighted.png)](图片/feedback-grid-2026-12-15-5-highlighted.png)

</details>

Meme 案例按截图中的点赞数从高到低排列，较低赞案例保留在[完整案例库](docs/gallery.md)。

| Meme 案例 | Meme 案例 |
| :---: | :---: |
| **那句好懂我是你说的 meme · 350 赞**<br><a href="图片/cases-2026-12-29/case-you-said-understand-me.png"><img src="图片/cases-2026-12-29/case-you-said-understand-me.png" alt="那句好懂我是你说的 meme · 350 赞的原始截图" width="440"></a> | **皮夹克 meme · 263 赞**<br><a href="图片/cases-2026-12-15/case-jensen-leather-jacket.png"><img src="图片/cases-2026-12-15/case-jensen-leather-jacket.png" alt="皮夹克 meme · 263 赞的原始截图" width="440"></a> |
| **X 一键转微信 meme · 222 赞**<br><a href="图片/cases-2026-12-24/case-x-to-wechat.png"><img src="图片/cases-2026-12-24/case-x-to-wechat.png" alt="X 一键转微信 meme · 222 赞的原始截图" width="440"></a> | **F1 第七名 meme · 193 赞**<br><a href="图片/Xnip2026-12-09_15-06-43.png"><img src="图片/Xnip2026-12-09_15-06-43.png" alt="F1 第七名 meme · 193 赞的原始截图" width="440"></a> |
| **豆包反驳还钱 meme · 182 赞**<br><a href="图片/cases-2026-12-25/case-doubao-repay.png"><img src="图片/cases-2026-12-25/case-doubao-repay.png" alt="豆包反驳还钱 meme · 182 赞的原始截图" width="440"></a> | **特惠车与精致生活 meme · 117 赞**<br><a href="图片/cases-2026-12-29/case-discount-car-lifestyle.png"><img src="图片/cases-2026-12-29/case-discount-car-lifestyle.png" alt="特惠车与精致生活 meme · 117 赞的原始截图" width="440"></a> |
| **海盗两选项与简历 meme · 113 赞**<br><a href="图片/cases-2026-12-29/case-pirates-two-options.png"><img src="图片/cases-2026-12-29/case-pirates-two-options.png" alt="海盗两选项与简历 meme · 113 赞的原始截图" width="440"></a> | **蓝色按钮求关心 meme · 83 赞**<br><a href="图片/cases-2026-12-29/case-blue-button-care.png"><img src="图片/cases-2026-12-29/case-blue-button-care.png" alt="蓝色按钮求关心 meme · 83 赞的原始截图" width="440"></a> |
| **服务器源 IP 暴露 meme · 73 赞**<br><a href="图片/cases-2026-12-29/case-server-ip-panik.png"><img src="图片/cases-2026-12-29/case-server-ip-panik.png" alt="服务器源 IP 暴露 meme · 73 赞的原始截图" width="440"></a> | **工地盒饭看见肉 meme · 68 赞**<br><a href="图片/cases-2026-12-29/case-lunch-meat.png"><img src="图片/cases-2026-12-29/case-lunch-meat.png" alt="工地盒饭看见肉 meme · 68 赞的原始截图" width="440"></a> |
| **Tibo 远程开机 meme · 65 赞**<br><a href="图片/cases-2026-12-29/case-tibo-remote-wakeup.png"><img src="图片/cases-2026-12-29/case-tibo-remote-wakeup.png" alt="Tibo 远程开机 meme · 65 赞的原始截图" width="440"></a> | **AGI 延长寿命 meme · 58 赞**<br><a href="图片/cases-2026-12-15/case-agi-longevity.png"><img src="图片/cases-2026-12-15/case-agi-longevity.png" alt="AGI 延长寿命 meme · 58 赞的原始截图" width="440"></a> |
| **男朋友工资 meme · 58 赞**<br><a href="图片/cases-2026-12-24/case-boyfriend-salary.png"><img src="图片/cases-2026-12-24/case-boyfriend-salary.png" alt="男朋友工资 meme · 58 赞的原始截图" width="440"></a> | **爸爸有效期 meme · 54 赞**<br><a href="图片/cases-2026-12-25/case-dad-name-tag.png"><img src="图片/cases-2026-12-25/case-dad-name-tag.png" alt="爸爸有效期 meme · 54 赞的原始截图" width="440"></a> |
| **人家都不要与凭什么不喝 meme · 50 赞**<br><a href="图片/cases-2026-12-29/case-nobody-wants-drink.png"><img src="图片/cases-2026-12-29/case-nobody-wants-drink.png" alt="人家都不要与凭什么不喝 meme · 50 赞的原始截图" width="440"></a> | [查看更多案例](docs/gallery.md) |

<details>
<summary>查看其他互动数据与点赞通知</summary>

<a href="图片/image.png"><img src="图片/image.png" alt="账号互动数据" width="440"></a>

<a href="图片/IMG_9389.PNG"><img src="图片/IMG_9389.PNG" alt="点赞通知" width="440"></a>

<a href="图片/IMG_9397.PNG"><img src="图片/IMG_9397.PNG" alt="点赞通知" width="440"></a>

</details>

## 为什么选择开源呢？

受益于开源，回馈于开源。

当然也有私心，获得更多的关注。

最重要的是想大家都能用起来，meme起来，让X贡献一点微不足道的幽默，这个世界已经很难了，不需要更多的糟糕


大家反感 AI 评论，制造大模型垃圾回复，很多时候ai评论污染回复区, 阻碍了真正的交流, 事实也确实如此，不少人会有一种被冒犯到的感觉。

![Kalu Kalu 关于 X 将自动化及低质量 LLM 回复归入 Probable Spam 的说明](docs/assets/x-probable-spam-llm-replies.png)

现在在 X 用 llm 回复敷衍了事，博取流量基本已经绝路了，Probable spam识别率非常高。只能走精品回复这条路，而 meme图回复就是一条路子，亲身实践过，效果很好，100 条 ai评论都不如 1 条好的神评。

用搞笑对抗荒谬  

但其实 AI 不差的，要看怎么用。

但我的从业经验以来，其实 大模型远比一般人有远见，更有智慧。前提是  重要的是给到足够的上下文，让他了解清楚什么状况。

为什么这么说呢，算是一些经验之谈吧

之前做ai社交产品时，研发的一套 AI 角色聊天算法，在有长久记忆+短期记忆动态加载的情况下，用户每天愿意花 2~3 个小时和 ai角色聊天，周末的时候甚至长达 5,6 个小时。

上线的时候我们都不敢相信，这不是比刷抖音的每日用户时长还高吗，但事实就是如此。

但生活中，已经很少有人愿意和你每天聊个几小时，而且还是在了解你生活很多细节的情况下，你说过的所有话，他/她都记得，无条件都倾听的所有情绪。

人类远比我们想象中更寂寞孤独。

AI的情绪价值是拉满的，陪伴价值也是。让 AI 赚钱 是一个思路，但让 AI 给世界带来一些 ** 笑容 ** ，我认为很有必要。


## 那这个 skill 是怎么做出来的呢？

有几个关键点。 

首先是爬取热门 meme图模板，我爬了大概 3 千张，中英各 1.5k左右，imgflip 和 memes.tw之类的网站。

然后是打标注，做数据标注，这一步最关键，要让 ai知道在什么语义下，什么帖子该用什么 meme模板。

还有就是背景知识补充，要检索一下相关的背景知识，避免跑题。

最后就是竞争比图，比笑点，分别做出 2 个meme图，更好的模型评判胜出图，人工接入把关。


## 其他用法
也不一定要用在 X 的回复评论区，也可以直接给帖子配图，也有很大的流量加成

我是因为小号，只能在评论区憋大招😂

最后无用之用，能博君一笑，大家一起来搞笑。

觉得有趣的，可以点个赞，点个 star ，让我有更多动力做出好玩的东西。


## 顺便介绍一下我自己


我是[ @Trend（meme版）](https://x.com/trend033)，做了十年 AI 算法，曾负责台湾社交榜 Top1、巴西摄影榜 Top8 App 的核心算法实现（均为历史最高排名）。

Kaggle Expert，2 银 1 铜，长桥证券 2025 年度最佳作者，8K+桥友关注。

业余做了 Options Daily（3K MRR optionsdaily.app ）和市场恐慌情绪观察工具，关注期权异动、LEAPS call 和市场情绪。

分享 AI 实战、AI 变现经验、做产品和看市场的心得，欢迎关注交流~


---

## [查看更多案例（全部103张原图）](docs/gallery.md)

