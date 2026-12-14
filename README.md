<p align="center"><img src="docs/assets/cover-meme.png" alt="我是来搞笑的：一本正经的橘猫举着尖叫鸡" width="100%"></p>

## 安装与使用

目前仅支持图片 meme；后续使用人数多了，会增加 GIF 模式。

**[下载 Meme 图库（3,156 张，约851 MB）](https://github.com/trend033/x-meme-reply/releases/download/meme-library-v1/x-meme-library-3156.zip)**

解压后打开 `index.html` 离线浏览，并向 skill 提供解压后 `manifest.json` 的绝对路径（图片相对于该 manifest 所在目录解析）。

```sh
git clone https://github.com/trend033/x-meme-reply.git
cd x-meme-reply
python3 scripts/install.py
```

[安装与使用教程](docs/getting-started.md) · [配置与排障](docs/configuration.md) · [Skill 入口](skills/x-meme-reply/SKILL.md) · [English](README.en.md)

做了一个搞笑meme评论的 skill，3 天就 1.2K 点赞。预计10 来天能有万赞

现在免费开源


每天都是坏消息满天飞，只要看了，不可避免，心里都充斥着很多负面情绪，并且还不自知，没有察觉到。

在这个严肃世界，悲观世界里，需要一点幽默的调料。

我们简中区都太紧张焦虑了

内容不是搞钱 就是薅羊毛 就是股票 加密大饼

我想做点不一样的，给大家紧张的生活带来一点乐子

这个 meme skill 是这样的思路出发点：在了解到足够上下文的情况下，ai的幽默细胞不比人差。

meme 图让大家能噗嗤一笑，会心一笑，那就够了。至于赚不赚钱，能不能涨粉，先放一边，无用之用。

做了一段时间，好评如潮，原贴作者不少都会点赞，会心一笑，一些还是几十万+粉作者也是。


点赞/观看比=1%左右，最高到 5%，很多都是榜一最高赞评论。

几天时间上千赞，相对于我这可怜的粉丝数，已经算是很夸张了。

可惜现在已经不算回复的 impressions 了，不然很快就能有创作收益。
![alt text](./图片/image.png)

话不多说，上图最真实。

## 互动反馈（四宫格）

新增 11 张互动截图，按账号粉丝数从高到低整理为三组四宫格。每组按左上、右上、左下、右下的顺序阅读，最后一格为案例概览。粉丝数以截图中显示为准；截图记录于 2026 年 12 月 14 日。

**第一组：硅谷王川 Chuan、AB Kuai.Dong、Clare Chen、蓝狐**

[![互动反馈四宫格：硅谷王川 Chuan、AB Kuai.Dong、Clare Chen、蓝狐点赞回复](图片/feedback-grid-2026-12-14-1.png)](图片/feedback-grid-2026-12-14-1.png)

**第二组：美研芒格君、seekinganythingbutalpha、Mcfly、oil-oil**

[![互动反馈四宫格：美研芒格君回复，seekinganythingbutalpha、Mcfly、oil-oil 点赞回复](图片/feedback-grid-2026-12-14-2.png)](图片/feedback-grid-2026-12-14-2.png)

**第三组：KC、灰太极 | Grey Dao、FN（@Nico1_Fn）**

[![互动反馈四宫格：KC 点赞回复，灰太极与 FN 的点赞及回复，以及案例概览](图片/feedback-grid-2026-12-14-3.png)](图片/feedback-grid-2026-12-14-3.png)

点击拼图可查看高清版本，也可以[逐张查看这 11 张原图](docs/gallery.md#互动反馈原图2026-12-14)。

## 更多 Meme 案例

![alt text](图片/Xnip2026-12-09_15-06-43.png)
![alt text](图片/Xnip2026-12-10_10-08-29.png)
![alt text](图片/Xnip2026-12-09_15-10-53.png)
![alt text](图片/Xnip2026-12-10_10-06-50.png)

![alt text](图片/Xnip2026-12-10_10-07-45.png)
![alt text](图片/Xnip2026-12-10_10-07-33.png)
![alt text](图片/IMG_9389.PNG) ![alt text](图片/IMG_9397.PNG)

![外汇交易员点赞回复的通知与公开账号卡片](图片/reply-like-fxtrader.png)
![alt text](图片/case-zhihu-deepseek.jpg)
![alt text](图片/case-thinkpad-king.jpg)
![alt text](图片/case-shenzhen-ai-dinner.jpg)


为什么选择开源呢？

受益于开源，回馈于开源。

当然也有私心，获得更多的关注。

最重要的是想大家都能用起来，meme起来，让X贡献一点微不足道的幽默，这个世界已经很难了，不需要更多的糟糕


大家反感 AI 评论，制造大模型垃圾回复，事实也确实如此，不少人会有一种被冒犯到的感觉。

但其实 AI 不差的，要看怎么用。

但我的从业经验以来，其实 大模型远比一般人有远见，更有智慧。前提是  重要的是给到足够的上下文，让他了解清楚什么状况。

为什么这么说呢，算是一些经验之谈吧

之前做ai社交产品时，研发的一套 AI 角色聊天算法，在有长久记忆+短期记忆动态加载的情况下，用户每天愿意花 2~3 个小时和 ai角色聊天，周末的时候甚至长达 5,6 个小时。

上线的时候我们都不敢相信，这不是比刷抖音的每日用户时长还高吗，但事实就是如此。

但生活中，已经很少有人愿意和你每天聊个几小时，而且还是在了解你生活很多细节的情况下，你说过的所有话，他/她都记得，无条件都倾听的所有情绪。

人类远比我们想象中更寂寞孤独。

AI的情绪价值是拉满的，陪伴价值也是。让 AI 赚钱 是一个思路，但让 AI 给世界带来一些笑容，我认为很有必要。


那这个 skill 是怎么做出来的呢，有几个关键点。 
首先是爬取热门 meme图模板，我爬了大概 3 千张，中英各 1.5k左右，imgflip 和 memes.tw之类的网站。

然后是打标注，做数据标注，这一步最关键，要让 ai知道在什么语义下，什么帖子该用什么 meme模板。

还有就是背景知识补充，要检索一下相关的背景知识，避免跑题

最后就是竞争比图，比笑点，分别做出 2 个meme图，更好的模型评判胜出图，人工接入把关。


最后无用之用，能博君一笑，大家一起来搞笑。
觉得有趣的，可以点个赞，点个 star ，让我有更多动力做出好玩的东西。



---

## [查看更多案例（全部45张原图）](docs/gallery.md)

