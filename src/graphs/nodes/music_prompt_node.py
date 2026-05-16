# -*- coding: utf-8 -*-
"""
节点④: 背景音乐提示词生成
根据文章风格生成背景音乐描述提示词
"""
import os
import json
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import MusicPromptInput, MusicPromptOutput
from coze_coding_dev_sdk import LLMClient
from langchain_core.messages import HumanMessage


def music_prompt_node(
    state: MusicPromptInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> MusicPromptOutput:
    """
    title: 音乐提示词生成
    desc: 根据文章主题和风格生成背景音乐描述
    integrations: 大语言模型
    """
    ctx = runtime.context
    
    # 从metadata读取LLM配置
    cfg_file = os.path.join(os.getenv("COZE_WORKSPACE_PATH"), config['metadata']['llm_cfg'])
    with open(cfg_file, 'r', encoding='utf-8') as fd:
        _cfg = json.load(fd)
    
    llm_config = _cfg.get("config", {})
    sp = _cfg.get("sp", "")
    up = _cfg.get("up", "")
    
    # 构建用户提示词
    user_prompt = up.format(
        title=state.article_title,
        content=state.article_content
    )
    
    # 调用LLM
    client = LLMClient(ctx=ctx)
    messages = [HumanMessage(content=user_prompt)]
    
    response = client.invoke(
        messages=messages,
        model=llm_config.get("model", "doubao-seed-2-0-lite-260215"),
        temperature=llm_config.get("temperature", 0.5),
        max_completion_tokens=llm_config.get("max_completion_tokens", 1024)
    )
    
    # 安全处理响应内容
    content = response.content
    if isinstance(content, list):
        text_parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                text_parts.append(item.get("text", ""))
        music_prompt = "".join(text_parts)
    else:
        music_prompt = str(content) if content else ""
    
    return MusicPromptOutput(music_prompt=music_prompt.strip())
