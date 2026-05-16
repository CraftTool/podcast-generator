# AI 播客生成器 - 项目文档

## 项目概述
- **名称**: AI Podcast Generator
- **功能**: 将文章URL转换为双人对话播客，支持语音合成和封面图生成

## 工作流架构

### 架构图
```
输入: 文章URL
      │
      ▼
┌──────────────────────────────┐
│ ① content_fetch [Task]       │
│ Fetch URL → 提取文章内容+标题 │
└─────────────┬────────────────┘
              │
    ┌─────────┼─────────┬──────────┐
    │         │         │          │
    ▼         ▼         ▼          ▼
┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
│②脚本   │ │③金句   │ │④音乐   │ │⑤封面   │  ← 4路并行
│生成    │ │提取    │ │提示词   │ │提示词   │    [Agent]
│[Agent] │ │[Agent] │ │[Agent] │ │[Agent] │
└───┬────┘ └───┬────┘ └────────┘ └───┬────┘
    │         │                      │
    │         │                      │
    │         │         ┌────────────┘
    │         │         │
    │         │         ▼
    │         │   ┌──────────────┐
    │         │   │⑦ cover_gen   │
    │         │   │ [Task]       │
    │         │   └──────┬───────┘
    │         │          │
    ▼         │          │
┌──────────────────┐     │
│⑥ tts_synthesis   │     │
│   [Task]         │     │
└──────┬───────────┘     │
       │                 │
       └────────┬────────┘
                │
                ▼
     ┌──────────────────────────────┐
     │ ⑧ podcast_compose [Task]     │
     │ 最终合成                      │
     └──────────────┬───────────────┘
                    │
                    ▼
          输出: final_result
```

## 节点清单

| 节点名 | 文件位置 | 类型 | 功能描述 | 分支逻辑 | 配置文件 |
|-------|---------|------|---------|---------|---------|
| content_fetch | `nodes/content_fetch_node.py` | task | 抓取URL文章内容 | - | - |
| script_gen | `nodes/script_gen_node.py` | agent | 生成双人对话脚本 | - | `config/script_gen_llm_cfg.json` |
| key_points | `nodes/key_points_node.py` | agent | 提取金句和数据 | - | `config/key_points_llm_cfg.json` |
| music_prompt | `nodes/music_prompt_node.py` | agent | 生成音乐提示词 | - | `config/music_prompt_llm_cfg.json` |
| cover_prompt | `nodes/cover_prompt_node.py` | agent | 生成封面提示词 | - | `config/cover_prompt_llm_cfg.json` |
| tts_synthesis | `nodes/tts_synthesis_node.py` | task | TTS语音合成拼接 | - | - |
| cover_gen | `nodes/cover_gen_node.py` | task | 生成封面图 | - | - |
| podcast_compose | `nodes/podcast_compose_node.py` | task | 最终播客合成 | - | - |

**类型说明**: task(任务节点) / agent(大模型Agent) / condition(条件分支) / looparray(列表循环) / loopcond(条件循环)

## 技能使用

| 节点 | 使用技能 | 用途 |
|-----|---------|------|
| content_fetch | Fetch URL | 抓取文章URL内容 |
| script_gen | 大语言模型 | 生成双人对话脚本 |
| key_points | 大语言模型 | 提取金句和关键数据 |
| music_prompt | 大语言模型 | 生成背景音乐描述 |
| cover_prompt | 大语言模型 | 生成封面图提示词 |
| tts_synthesis | TTS语音合成 | 双人语音合成与拼接 |
| cover_gen | 图像生成 | 生成播客封面图 |
| podcast_compose | 对象存储 | 素材转存与最终输出 |

## 文件结构

```
src/graphs/
├── state.py                    # 状态定义
├── graph.py                    # 主图编排
└── nodes/
    ├── __init__.py
    ├── content_fetch_node.py    # 节点①
    ├── script_gen_node.py       # 节点②
    ├── key_points_node.py       # 节点③
    ├── music_prompt_node.py      # 节点④
    ├── cover_prompt_node.py     # 节点⑤
    ├── tts_synthesis_node.py    # 节点⑥
    ├── cover_gen_node.py        # 节点⑦
    └── podcast_compose_node.py  # 节点⑧

config/
├── script_gen_llm_cfg.json     # 脚本生成配置
├── key_points_llm_cfg.json     # 金句提取配置
├── music_prompt_llm_cfg.json   # 音乐提示词配置
└── cover_prompt_llm_cfg.json   # 封面提示词配置
```

## 使用说明

### 输入参数
```python
{
    "article_url": "https://example.com/article"
}
```

### 输出格式
```python
{
    "title": "文章标题",
    "podcast_url": "https://storage.example.com/podcast_xxx.mp3",
    "cover_image_url": "https://storage.example.com/cover_xxx.png",
    "key_points": ["金句1", "金句2", ...],
    "music_style": "背景音乐风格描述",
    "metadata": {...}
}
```

## 双人对话脚本格式

节点②生成的脚本遵循以下格式：
```
[Host A]
大家好，欢迎收听本期播客！今天我们要聊的话题是...

[Host B]
没错，这篇文章真的很有意思。它主要讲了...

[Host A]
其中最让我印象深刻的是...

[Host B]
确实，根据文章分析...

[Host A]
好了，今天的分享就到这里，我们下期再见！

[Host B]
感谢收听，别忘了点赞关注哦！
```

TTS节点会根据发言人自动分配声音：
- **Host A**: 男声 (zh_male_m191_uranus_bigtts)
- **Host B**: 女声 (zh_female_xiaohe_uranus_bigtts)
