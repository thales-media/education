# 圣诞节文章发布说明

拟于 **2026年12月23日** 发布。正文开头的“明天”指12月24日，“后天”指12月25日。

## 微信公众号

1. 在浏览器打开 `wechat-copy.html`，把标题和正文分别复制到公众号编辑器。公众号封面使用 `assets/cover.png`。
2. 正文的12张小图位于 `assets/vocabulary/`。复制后如有图片显示异常，在编辑器里上传对应的小图。原稿显示宽度为64像素。
3. 上传 `audio/` 里的10个WAV，按文件名替换正文里对应的【在此插入音频】标记。两段合读各占一个音频组件。
4. 在手机端预览，确认图片、10个音频组件和开头的日期，再发布。

## 10条音频的顺序

| 文件 | 朗读内容 |
| --- | --- |
| `01-christmas-and-christmas-eve.wav` | Christmas，停顿后读 Christmas Eve |
| `02-christmas-tree.wav` | Christmas tree |
| `03-ornament.wav` | ornament |
| `04-stocking.wav` | stocking |
| `05-santa-claus.wav` | Santa Claus |
| `06-reindeer.wav` | reindeer |
| `07-sleigh.wav` | sleigh |
| `08-carol.wav` | carol |
| `09-gingerbread.wav` | gingerbread |
| `10-christmas-greetings.wav` | Merry Christmas! 停顿后读 Wishing you a wonderful Christmas! |

## 正文和点读版

- `index.md` 是正文源稿，附美式音标、译文及参考出处。文末逐条列出可点击的完整网址，公众号排版稿显示相同的完整网址，便于复制为纯文本。
- `read-and-listen.html` 是独立点读页。用浏览器打开，即可按条播放、慢速播放或顺序跟读。图片和音频都已内嵌，解压后也可以单独使用。
- `christmas-publish-kit.zip` 收录正文、两份HTML、全部图片和10条音频。音频由 Windows 的 Microsoft Zira 合成，插画生成提示词见 `assets/prompts.md`。

如修改正文或音频后需要重打包，在仓库根目录执行 `python articles/christmas/build.py`（需要 Python 的 Markdown 包）。如需重新合成音频，可先在 Windows PowerShell 中运行 `articles/christmas/generate-audio.ps1`。
