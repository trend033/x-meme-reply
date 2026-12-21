# 安装、图库下载与使用

```sh
git clone https://github.com/trend033/x-meme-reply.git
cd x-meme-reply
python3 -m pip install Pillow==11.3.0
python3 scripts/install.py
```

默认安装到 ${CODEX_HOME:-$HOME/.codex}/skills/x-meme-reply。已有目录不覆盖；自行备份和审阅后再更新。可用 --skills-dir 指定宿主技能根目录。重启会话并确认能发现 $x-meme-reply。需要 Python3.10+、图像输入模型、只读读帖能力与附件交付。机械脚本安装 Pillow==11.3.0。没有在线模型或 X 客户端内置。

## 新版图库 v2-20261215

沿用 [meme-library-v1 Release](https://github.com/trend033/x-meme-reply/releases/tag/meme-library-v1)，保留旧 ZIP 与 SHA256SUMS.txt。新版单独 [SHA256SUMS-v2-20261215.txt](https://github.com/trend033/x-meme-reply/releases/download/meme-library-v1/SHA256SUMS-v2-20261215.txt)；从 Release 下载下表文件。静态和 GIF 使用两个独立空目录，避免 manifest 重名覆盖。

| 模式 | 文件 |
| --- | --- |
| static | x-meme-static-v2-20261215-part01.zip |
| gif | x-meme-gif-v2-20261215-part01.zip 至 part04.zip（四个都需下载） |
| mixed | 两套均下载、分别解压并配置 |

推荐只导入制图需要的素材：把对应分包放入 `downloads`，执行所需命令。脚本不联网；校验分包、清单和全部模板的 SHA-256，解码所有技术可用图，跳过网页和额外源文件。结果是 `static-library/manifest.json` 和 `gif-library/manifest.json`，以及各自的 `media/`。两套合计约 4.26 GB 媒体；下载分包另需约 6.65 GB。已有目录不覆盖。

```sh
python3 scripts/import_library.py static downloads static-library
python3 scripts/import_library.py gif downloads gif-library
```

已手动解压 v2 的用户无需重复导入。若还需原始来源备份和离线网页，可改用以下完整解压方式：

```sh
shasum -a 256 -c SHA256SUMS-v2-20261215.txt
mkdir static-library gif-library
unzip -n x-meme-static-v2-20261215-part01.zip -d static-library
unzip -n x-meme-gif-v2-20261215-part01.zip -d gif-library
unzip -n x-meme-gif-v2-20261215-part02.zip -d gif-library
unzip -n x-meme-gif-v2-20261215-part03.zip -d gif-library
unzip -n x-meme-gif-v2-20261215-part04.zip -d gif-library
```

只下载一套时，校验文件另一套会显示未找到；已下载的所有文件必须 OK 后使用，或从校验文件中取对应整行到独立校验文件。各 part 是可独立解压的 ZIP，不是字节切割包，不用 cat 拼接。解压前保留空目录；-n 不覆盖已有文件。索引/manifest 位于各套最后一个分片，所有分片解压后才完整。打开 library/index.html 离线分页浏览，每页100条。

配置 local_library.static_manifest 指向 static-library/library/manifest.json，gif_manifest 指向 gif-library/library/manifest.json；可用自己的绝对配置路径，公开 manifest 内只有包内相对媒体路径。静态3156条、864852606素材字节；GIF库存2000条、3397152467 GIF字节，另保留2368658473原素材字节；GIF可用1972（995EN/977ZH），23非正时长另5资源超限，仍保留原字节但明确不可用。技术可用不是版权许可，保留来源/watermark，核对各条 rights。

## 制作

```text
用 $x-meme-reply 为 https://x.com/<author>/status/<numeric-id> 制作 meme
默认静态单图、不评分，图内简体中文，中英笑点报告，只交付不发布
```

纯GIF加 media_mode=gif；混合加 media_mode=mixed、gif_ratio=0.4，稳定选择在一个 request_id 上只做一次。可选 variant_count=2（两张不同原模板、允许同笑点）；另加 scoring=true 才比较，单图开启评分报错。每路完整输入，默认不启动B；无独立终审。实际查看完整原帖全部源图、模板首帧后规划，只加白字黑描边，含固定字<=40，允许问句、新增句末不加句号。

也可直接提供原文与配图。按照[制作步骤](../skills/x-meme-reply/references/execution.md)运行 `candidates` 和 `render`。仅交付实际 PNG/GIF 与一份中英 `report.md`。实际比较才有六项得分、理由和推荐；无评分不编造。候选、源材料、预览和本地历史不随结果交付。用户链接制作不等于自动回帖授权。

## 自建索引与检查

```sh
python3 scripts/build_library.py /path/to/source/manifest.json /new/output --kind static
python3 scripts/build_library.py /path/to/gif/manifest.json /new/gif-output --kind gif
python3 scripts/check_library.py /path/to/extracted/library/manifest.json
```

自建 ZIP 只供本机使用，保留媒体原字节，可能带元数据；不要将原片、原始清单、个人配置或历史直接发布。GIF 源清单需要 original_download_path 和 source_media_sha256。查看 [schema](../data/library.schema.json) 和 [版本索引](../data/library-v2-20261215.json)。

仓库维护者可用 `python3 scripts/build_features.py manifest-static-v2-20261215.json manifest-gif-v2-20261215.json` 从 Release 上两个原始清单复现技能的场景索引。它只接受指定 SHA，输出素材摘要与有限场景分类，不收录原文、用户记录和网址。自建素材在检索时本地计算场景。运行 `python3 -B -m unittest discover -s scripts` 验证行为，测试不连接线上模型或 X。
