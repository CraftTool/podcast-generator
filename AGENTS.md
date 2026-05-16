## 项目概述
- **名称**: AI 播客生成器
- **功能**: 输入文章URL，自动生成双人对话播客（音频+封面+金句+音乐风格）

### 节点清单
| 节点名 | 文件位置 | 类型 | 功能描述 | 分支逻辑 | 配置文件 |
|-------|---------|------|---------|---------|---------|
| content_fetch | `nodes/content_fetch_node.py` | task | 抓取URL文章内容 | - | - |
| script_gen | `nodes/script_gen_node.py` | agent | 生成双人对话脚本 | - | `config/script_gen_llm_cfg.json` |
| key_points | `nodes/key_points_node.py` | agent | 提取金句与关键数据 | - | `config/key_points_llm_cfg.json` |
| music_prompt | `nodes/music_prompt_node.py` | agent | 生成音乐风格描述 | - | `config/music_prompt_llm_cfg.json` |
| cover_prompt | `nodes/cover_prompt_node.py` | agent | 生成封面图提示词 | - | `config/cover_prompt_llm_cfg.json` |
| tts_synthesis | `nodes/tts_synthesis_node.py` | task | 双人语音TTS合成拼接 | - | - |
| cover_gen | `nodes/cover_gen_node.py` | task | 生成封面图片 | - | - |
| podcast_compose | `nodes/podcast_compose_node.py` | task | 最终播客合成输出 | - | - |

**类型说明**: task(task节点) / agent(大模型) / condition(条件分支) / looparray(列表循环) / loopcond(条件循环)

## 执行流程
1. **content_fetch** → 抓取文章内容
2. **4路并行**: script_gen + key_points + music_prompt + cover_prompt
3. **tts_synthesis** ← script_gen完成后执行
4. **cover_gen** ← cover_prompt完成后执行
5. **podcast_compose** ← tts_synthesis + cover_gen完成后汇聚

## 技能使用
- 节点`content_fetch`使用技能Fetch URL
- 节点`script_gen`, `key_points`, `music_prompt`, `cover_prompt`使用技能LLM
- 节点`tts_synthesis`使用技能Audio (TTS)
- 节点`cover_gen`使用技能Image Generation
- 节点`podcast_compose`使用技能Object Storage
