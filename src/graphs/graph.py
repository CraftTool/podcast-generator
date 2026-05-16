# -*- coding: utf-8 -*-
"""
AI 播客生成器 - 主图编排
实现4路并行（脚本/金句/音乐/封面提示词）+ 两级汇聚（先TTS+生图并行，再最终合成）
"""
from langgraph.graph import StateGraph, END
from graphs.state import (
    GlobalState,
    GraphInput,
    GraphOutput,
    ContentFetchInput,
    KeyPointsInput,
    MusicPromptInput,
    CoverPromptInput,
    TtsSynthesisInput,
    CoverGenInput,
    PodcastComposeInput
)

# 导入节点函数
from graphs.nodes.content_fetch_node import content_fetch_node
from graphs.nodes.script_gen_node import script_gen_node
from graphs.nodes.key_points_node import key_points_node
from graphs.nodes.music_prompt_node import music_prompt_node
from graphs.nodes.cover_prompt_node import cover_prompt_node
from graphs.nodes.tts_synthesis_node import tts_synthesis_node
from graphs.nodes.cover_gen_node import cover_gen_node
from graphs.nodes.podcast_compose_node import podcast_compose_node


def build_podcast_graph():
    """
    构建AI播客生成器工作流
    
    架构：
    输入: article_url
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
        │         │                        │
        │         │                        │
        │         │         ┌──────────────┘
        │         │         │
        │         │         ▼
        │         │   ┌──────────────┐
        │         │   │⑦ cover_gen   │
        │         │   │ [Task]       │
        │         │   │ 生图技能      │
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
    """
    
    # 创建状态图
    builder = StateGraph(
        GlobalState,
        input_schema=GraphInput,
        output_schema=GraphOutput
    )
    
    # ========== 添加节点 ==========
    
    # ① 内容抓取节点
    builder.add_node(
        "content_fetch",
        content_fetch_node,
        metadata={"type": "task"}
    )
    
    # ② 脚本生成节点 (Agent)
    builder.add_node(
        "script_gen",
        script_gen_node,
        metadata={"type": "agent", "llm_cfg": "config/script_gen_llm_cfg.json"}
    )
    
    # ③ 金句提取节点 (Agent)
    builder.add_node(
        "key_points",
        key_points_node,
        metadata={"type": "agent", "llm_cfg": "config/key_points_llm_cfg.json"}
    )
    
    # ④ 音乐提示词节点 (Agent)
    builder.add_node(
        "music_prompt",
        music_prompt_node,
        metadata={"type": "agent", "llm_cfg": "config/music_prompt_llm_cfg.json"}
    )
    
    # ⑤ 封面提示词节点 (Agent)
    builder.add_node(
        "cover_prompt",
        cover_prompt_node,
        metadata={"type": "agent", "llm_cfg": "config/cover_prompt_llm_cfg.json"}
    )
    
    # ⑥ TTS语音合成节点
    builder.add_node(
        "tts_synthesis",
        tts_synthesis_node,
        metadata={"type": "task"}
    )
    
    # ⑦ 封面图生成节点
    builder.add_node(
        "cover_gen",
        cover_gen_node,
        metadata={"type": "task"}
    )
    
    # ⑧ 最终合成节点
    builder.add_node(
        "podcast_compose",
        podcast_compose_node,
        metadata={"type": "task"}
    )
    
    # ========== 设置入口点 ==========
    builder.set_entry_point("content_fetch")
    
    # ========== 添加边 ==========
    
    # ① -> ②③④⑤ (4路并行) - 使用条件边实现真正并行
    def parallel_routes(state: ContentFetchInput) -> list:
        """返回所有并行目标节点"""
        return ["script_gen", "key_points", "music_prompt", "cover_prompt"]
    
    builder.add_conditional_edges(
        source="content_fetch",
        path=parallel_routes,
        path_map={
            "script_gen": "script_gen",
            "key_points": "key_points",
            "music_prompt": "music_prompt",
            "cover_prompt": "cover_prompt"
        }
    )
    
    # ② -> ⑥ (脚本完成后进行TTS)
    builder.add_edge("script_gen", "tts_synthesis")
    
    # ⑤ -> ⑦ (封面提示词完成后生成封面图)
    builder.add_edge("cover_prompt", "cover_gen")
    
    # ⑥ + ⑦ -> ⑧ (两级汇聚：TTS和封面图都完成后进行最终合成)
    builder.add_edge(
        ["tts_synthesis", "cover_gen"],
        "podcast_compose"
    )
    
    # ⑧ -> 结束
    builder.add_edge("podcast_compose", END)
    
    # 编译图
    return builder.compile()


# 全局工作流实例
main_graph = build_podcast_graph()
