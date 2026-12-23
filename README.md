# tech-notes
广和通开发者的技术分享与问题排查沉淀

## 目录结构

```
tech-notes/
├── README.md                  本文件，索引表在最后
├── _authors.md                GitHub ID ↔ 姓名 对照表
├── posts/
│   ├── zuoyu-wang/            每个人一个目录，用 GitHub ID 命名
│   │   ├── 2026-12-22-le270-power-debug/
│   │   │   ├── index.md
│   │   │   └── assets/
│   │   │       ├── 01-current-wave.png
│   │   │       └── 02-log.png
│   │   └── 2026-12-15-at-command-notes/
│   │       ├── index.md
│   │       └── assets/
│   └── zhang-san/
│       └── 2026-12-18-ddc-x7-flash/
│           ├── index.md
│           └── assets/
├── templates/post-template.md  模板，复制这个开始写
└── scripts/build_index.py      校验 + 刷新索引表
```

## 新增一篇

1. 打开 `posts/`，进你自己的目录。第一次写、还没有目录的，按下面「命名规则」新建。
2. 右上角 `Add file` → `Create new file`。
3. 文件名填 `2026-12-22-le270-power-debug/index.md`。中间的斜杠**是半角**，输入后前一段会自动变成目录，这就是新建文件夹的方式，GitHub 没有单独的"新建文件夹"按钮。如果斜杠变成了 `、`，先把输入法切到英文。

加图片：进到这篇帖子的文件夹里 → `Add file` → `Upload files` → 拖进去，正文里用 `![](assets/01-xxx.png)` 引用。

## 命名规则

| 对象 | 规则 | 例子 |
|---|---|---|
| 作者目录 | 你的 GitHub ID，全小写，用连字符 | `zuo` |
| 帖子目录 | `YYYY-MM-DD-英文短slug` | `2026-12-22-le270-power-debug` |
| 正文 | 固定叫 `index.md` | `index.md` |
| 图片 | 放 `assets/`，两位序号开头 | `01-current-wave.png` |

几个说明：

- 日期是**发布/分享的日期**，不是写作日期。文件名以日期开头，目录按字母排序就是时间顺序。
- 帖子目录名用英文，中文标题写在 front matter 的 `title` 里。中文目录会在 URL 和命令行里变成一串百分号编码，很难看也很难念。
- 作者目录**先登记再建**：在 `_authors.md` 里加一行 `| GitHub ID | 姓名 |`。


## 索引表

<!-- index:start -->
| 日期 | 作者 | 标题 | 标签 |
|---|---|---|---|
| 2026-12-23 | 魏泽瑄 | [从 SC171V3 到银河通用 G1，如何复用星宝的语音唤醒程序](posts/wzx2007/2026-12-23-sc171v3-g1-voice/index.md) | SC171V3, 语音唤醒, 跨平台移植, 机器人 |
| 2026-12-23 | 黄钧渝 | [拾影开发笔记（一）：STM32 控制舵机换机位，什么时候通知电脑拍照？](posts/deep-snow1/2026-12-23-stm32-camera-pan/index.md) | STM32, 舵机, 桌面机器人 |
| 2026-11-18 | 杨程发 | [AIE Shanghai 2026 工程干货总结](posts/munos1233/2026-11-18-aie-shanghai-2026/index.md) | AIE, Agent, Harness, 技术分享 |
<!-- index:end -->
