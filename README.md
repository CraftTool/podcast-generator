# AI 播客生成器

基于文章URL自动生成双人对话播客的智能工作流。

## 功能概述

输入一篇网络文章URL，自动完成以下任务：
- 📖 提取文章内容与标题
- 🎙️ 生成双人对话播客脚本
- 💬 提取金句与关键数据
- 🎵 生成背景音乐风格描述
- 🖼️ 生成封面图提示词
- 🔊 合成双人语音播客音频
- ✨ 生成封面图片
- 🎧 最终播客合成

## 工作流架构

```
输入: 文章URL
  │
  ▼
┌─────────────────────────────────────┐
│ ① content_fetch [Task]              │
│ Fetch URL → 提取文章内容+标题        │
└─────────────┬───────────────────────┘
              │
    ┌─────────┼─────────┬──────────┐
    │         │         │          │
    ▼         ▼         ▼          ▼
┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
│②脚本   │ │③金句   │ │④音乐   │ │⑤封面   │
│生成    │ │提取    │ │提示词   │ │提示词   │
│[Agent] │ │[Agent] │ │[Agent] │ │[Agent] │
└───┬────┘ └───┬────┘ └───┬────┘ └───┬────┘
    │         │         │          │
    │         │         │          │
    │         │         │          └──────────┐
    │         │         │                     │
    │         │         │                     ▼
    │         │         │           ┌────────────────┐
    │         │         │           │ ⑦ cover_gen    │
    │         │         │           │ [Task]         │
    │         │         │           │ 生图技能       │
    │         │         │           └───────┬────────┘
    │         │         │                   │
    ▼         │         │                   │
┌──────────────────┐   │                   │
│⑥ tts_synthesis   │   │                   │
│   [Task]         │   │                   │
│ 分段TTS+拼接     │   │                   │
└───────┬──────────┘   │                   │
        │              │                   │
        └──────────────┼───────────────────┘
                       │ (汇聚)
                       ▼
        ┌──────────────────────────────┐
        │ ⑧ podcast_compose [Task]   │
        │ 最终合成: 音频+封面+元数据    │
        └──────────────┬───────────────┘
                       │
                       ▼
         输出: { podcast_url, cover_url, ... }
```

### 核心特性

- **4路并行**：脚本/金句/音乐/封面提示词同时生成
- **双人对话**：自动识别发言人，分配男声/女声
- **成本优化**：3/4使用Lite模型，仅脚本生成用Pro模型
- **完整交付**：播客音频URL + 封面图URL + 金句 + 音乐风格

## 本地运行

### 运行完整工作流
```bash
bash scripts/local_run.sh -m flow
```

### 运行特定节点
```bash
bash scripts/local_run.sh -m node -n node_name
```

### 启动HTTP服务
```bash
bash scripts/http_run.sh -m http -p 5000
```

## API 调用示例

```python
import requests

response = requests.post(
    "http://localhost:5000/invoke",
    json={
        "article_url": "https://example.com/article"
    }
)
result = response.json()
print(result["podcast_url"])      # 播客音频URL
print(result["cover_url"])        # 封面图URL
print(result["key_points"])        # 金句列表
print(result["music_style"])       # 音乐风格描述
```

## 输出示例

```json
{
  "title": "AI 播客：深入解读 GPT-5 的技术突破",
  "podcast_url": "https://oss.xxx/podcast_gpt5_20250507.mp3",
  "cover_url": "https://oss.xxx/cover_gpt5_20250507.png",
  "key_points": [
    "GPT-5 的参数规模达到 10 万亿级别",
    "推理能力相比 GPT-4 提升 40%"
  ],
  "music_style": "科技感电子音乐，节奏轻快，适合知识类播客",
  "metadata": {
    "source_url": "https://example.com/article",
    "script_length": 2450,
    "tts_segments": 24,
    "voices_used": ["zh_male_m191", "zh_female_xiaohe"]
  }
}
```

## 项目结构

```
├── config/                    # LLM配置文件
│   ├── script_gen_llm_cfg.json     # 脚本生成(Pro模型)
│   ├── key_points_llm_cfg.json     # 金句提取(Lite模型)
│   ├── music_prompt_llm_cfg.json    # 音乐提示词(Lite模型)
│   └── cover_prompt_llm_cfg.json    # 封面提示词(Lite模型)
├── src/
│   ├── graphs/
│   │   ├── state.py          # 状态定义
│   │   ├── graph.py          # 主图编排
│   │   └── nodes/            # 节点实现
│   │       ├── content_fetch_node.py
│   │       ├── script_gen_node.py
│   │       ├── key_points_node.py
│   │       ├── music_prompt_node.py
│   │       ├── cover_prompt_node.py
│   │       ├── tts_synthesis_node.py
│   │       ├── cover_gen_node.py
│   │       └── podcast_compose_node.py
│   └── main.py
├── scripts/
│   ├── local_run.sh
│   └── http_run.sh
├── AGENTS.md                  # 工作流索引文档
└── README.md
```

## 依赖技能

- Fetch URL：网页内容抓取
- LLM (Doubao)：文本生成与理解
- TTS：语音合成
- Image Generation：封面图生成
- Object Storage：文件存储与上传
