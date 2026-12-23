---
title: 从 SC171V3 到银河通用 G1，如何复用星宝的语音唤醒程序
date: 2026-12-23
author: wzx2007
tags:
  - SC171V3
  - 语音唤醒
  - 跨平台移植
  - 机器人
---

# 从 SC171V3 到银河通用 G1，如何复用星宝的语音唤醒程序

在基于广和通 SC171V3 开发套件的星宝早教陪伴桌前，孩子可以说“星宝星宝，我想玩颜色游戏”。换到奶酪检测现场，操作员说的是“星宝星宝，检查一下奶酪”。两句话有一个共同的难点：说话人不会特意停下来，等设备确认唤醒后再说后半句。

**SC171V3 上开发的星宝程序，最值得带到下一台设备上的部分，是它把“有人说话”“有人叫我”和“要我做什么”分开处理的方式。** G1 沿用了断句、识别和名字匹配的处理流程，换了录音与识别接口，又让唤醒模块把同一句里的任务内容交给机器人。沿着这句话走一遍，就能看清哪些代码有泛用性，哪些参数必须在现场重测。

## 一、从板端程序找到迁移起点

[星宝陪伴桌](https://github.com/wzx2007/xingbao/tree/92abbe77cf0619323639351088ce3f53c28ceec0)把语音、视觉和触屏交互接到会话中枢。只看唤醒这一段，[板端的 asr_wake_word.py](https://github.com/wzx2007/xingbao/blob/92abbe77cf0619323639351088ce3f53c28ceec0/edge_computing/xingbao_companion_project/multimodal/asr_wake_word.py) 已经把录音、关键词检测和语音识别分开。程序可以先用本地关键词检测（KWS）判断是否听到名字，未命中时再把语音片段交给自动语音识别（ASR），从转写文本里找“星宝”。

这给迁移留下了一个很实用的切入点。拿到一段文字后，判断“星宝”有哪些常见的同音写法，既不需要知道麦克风接在哪个端口，也不需要知道下一步会打开游戏还是启动检测。[G1 的 wake_asr.py](https://github.com/wzx2007/cheese-inspection-g1/blob/d1558cf072de9111dd3b01591eff64498f4cd92d/scripts/voice/wake_asr.py) 在文件开头逐项记录了这次移植。

| 处理环节 | SC171V3 上的实现 | G1 上的处理 |
| --- | --- | --- |
| 截取一句话 | `capture_utterance_vad()` 用 WebRTC VAD 判断语音活动 | `MicRecorder.record_utterance()` 从机器人音频流取样，按自适应音量阈值断句 |
| 把声音转成文字 | 板端可接本地 Sherpa-ONNX | `CloudVoice.asr()` 调用云端识别，保留超时和退避处理 |
| 判断是否叫了名字 | `_wake_match_detail()` 匹配别名、拼音和近音字 | `wake_match_detail()` 沿用三类匹配，`split_wake()` 再检查位置并提取后半句 |
| 响应请求 | 会话中枢协调触屏、游戏和语音反馈 | `VoiceCore.handle()` 区分聊天、查询结果和启动检测 |

一个容易踩坑的细节是返回值顺序。板端匹配函数返回 `(命中方式, 关键词)`，G1 返回 `(关键词, 命中方式)`。两个值都是字符串，写反了也可能运行到下一步。因此迁移测试要核对具体字段，光看设备有没有应声还不够。

## 二、为什么 G1 调换了识别顺序

如果本地关键词检测足够可靠，先在设备上识别名字就能省去一次网络请求。但 G1 的移植记录里有一组反差很大的数字：本地 sherpa-onnx 关键词模型在合成音回放上能打到 1.00 分，在现场收集的 441 段真人喊声中只命中了 10 段，约 2.3%。前者是单次模型分数，后者是这批录音的命中率。两者不能直接换算，也不能用来评价 SC171V3 的唤醒表现。

因此，[G1 的默认监听循环](https://github.com/wzx2007/cheese-inspection-g1/blob/d1558cf072de9111dd3b01591eff64498f4cd92d/scripts/voice/assistant.py)先在本地把人声切成短句，再优先做云端转写，文本未命中时还可以用本地 KWS 复查。这样做有两个直接后果。

- 一次转写就能得到“星宝星宝”和“检查一下奶酪”。即使用户一口气说完，也有机会保留完整指令。
- 设备在确认有人叫它之前，就可能把周围的人声片段送到云端。部署时要考虑网络延迟、调用量和现场对音频外发的要求。换到离线场景，可以沿用文本匹配逻辑，重新接入并验证本地识别器。

这也是 SC171V3 成果能跨设备使用的关键。板端已经提供了两条判断路径，G1 可以根据真人录音调整调用顺序。现场测得的阈值和命中率则只对相应设备、模型和样本负责。

## 三、把一句话拆开，看看机器人究竟收到了什么

进入 [G1 仓库的 scripts 目录](https://github.com/wzx2007/cheese-inspection-g1/tree/d1558cf072de9111dd3b01591eff64498f4cd92d/scripts)，用默认配置直接调用文本函数，无需机器人、麦克风或云端密钥。

```python
from voice.wake_asr import split_wake

print(split_wake("星宝星宝，检查一下奶酪"))
# (True, '检查一下奶酪', '星宝星宝', 'exact_alias')
```

四个返回值依次表示是否唤醒、剩余指令、匹配到的名字、判定原因。下面是同一函数的离线实测结果。

| 转写文本 | 文本判定 | 交给下一步的内容 | 原因 |
| --- | --- | --- | --- |
| 星宝星宝，检查一下奶酪 | 唤醒 | 检查一下奶酪 | `exact_alias` |
| 星宝星宝 | 唤醒 | 空，等待下一句话 | `exact_alias` |
| 刚才那块奶酪是星宝检查的 | 不唤醒 | 空 | `not_head` |
| 检查一下奶酪 | 不唤醒 | 空 | `none` |

第三句最能说明为什么要在新场景里加一道判断。旁观者在谈论机器人，文本里确实有“星宝”。G1 默认只接受名字前面最多有一个字符的情况，位置按清理标点和空白后的文本计算。这样既能容纳“哎，星宝”，又能排除表中这句转述。这里测的是文本分支，整机还要单独验证录音、转写和本地复查的表现。

即使第一句成功唤醒，语音模块交出去的也只是“检查一下奶酪”。[意图路由](https://github.com/wzx2007/cheese-inspection-g1/blob/d1558cf072de9111dd3b01591eff64498f4cd92d/scripts/voice/intent_llm.py)负责区分启动任务和普通对话。[VoiceCore.handle()](https://github.com/wzx2007/cheese-inspection-g1/blob/d1558cf072de9111dd3b01591eff64498f4cd92d/scripts/xingbao.py) 在对讲模式下只复述任务，允许运动且判为启动任务时才调用 `run_task()`。后面的双面检查、霉点计数和分流分别由 [G1 动作流程](https://github.com/wzx2007/cheese-inspection-g1/blob/d1558cf072de9111dd3b01591eff64498f4cd92d/scripts/demo_cheese.py)、[视觉检测](https://github.com/wzx2007/cheese-inspection-g1/blob/d1558cf072de9111dd3b01591eff64498f4cd92d/scripts/vision/mold.py)和[路线控制](https://github.com/wzx2007/cheese-inspection-g1/blob/d1558cf072de9111dd3b01591eff64498f4cd92d/scripts/mission/route.py)完成。陪伴桌的触屏游戏和机械臂历史代码都不需要随语音模块一起搬过来。

## 四、下一次迁移，按什么顺序验收

1. **先验文本。** 在 G1 项目的 `scripts/` 下执行 `python -m voice.wake_asr`。再把新业务的真实说法加入上表，覆盖只喊名字、连说指令、旁人转述和无唤醒词四类。每条同时检查是否唤醒、剩余内容和判定原因。
2. **再验声音。** 用目标设备采集真人近讲、远讲、背景交谈和设备自身播报。用同一批录音比较本地优先与转写优先，分别统计漏唤醒、误唤醒、指令保留完整率和响应时间。漏掉名字与截掉后半句话要分开统计，前者查匹配和模型，后者先查断句和录音缓存。
3. **最后接业务。** 先让新设备只复述听到的任务。以 G1 为例，“检查一下奶酪”和“刚才检查得怎么样”都带有“检查”，前者请求新任务，后者查询已有结果。确认两句走向不同分支，再按[上机说明](https://github.com/wzx2007/cheese-inspection-g1/blob/d1558cf072de9111dd3b01591eff64498f4cd92d/README.md)验证执行端。

从陪伴桌到检测机器人，最小的复用单元可以小到一个只吃文本的名字匹配函数，也可以扩展到带断句、识别、超时和复查的整套监听流程。判断迁移是否成功，有一个比“它还会回应星宝吗”更具体的问题：**换了麦克风、算力平台和任务之后，用户只说一遍，应用能否收到完整、正确的那半句指令？**

---

本文对照 [SC171V3 星宝 92abbe7](https://github.com/wzx2007/xingbao/tree/92abbe77cf0619323639351088ce3f53c28ceec0) 与 [G1 d1558cf](https://github.com/wzx2007/cheese-inspection-g1/tree/d1558cf072de9111dd3b01591eff64498f4cd92d)。441 段录音的数据引自 [G1 移植记录](https://github.com/wzx2007/cheese-inspection-g1/blob/d1558cf072de9111dd3b01591eff64498f4cd92d/scripts/voice/wake_asr.py)，本次复核覆盖离线文本与程序自测，未重新采集或回放现场录音。
