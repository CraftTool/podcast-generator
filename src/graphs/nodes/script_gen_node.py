# -*- coding: utf-8 -*-
"""
节点②: 双人对话脚本生成
使用LLM生成播客双人对话脚本
"""
import os
import json
import re
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import ScriptGenInput, ScriptGenOutput
from coze_coding_dev_sdk import LLMClient
from langchain_core.messages import HumanMessage


def script_gen_node(
    state: ScriptGenInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> ScriptGenOutput:
    """
    title: 脚本生成
    desc: 根据文章内容生成双人对话播客脚本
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
        model=llm_config.get("model", "doubao-seed-2-0-pro-260215"),
        temperature=llm_config.get("temperature", 0.7),
        max_completion_tokens=llm_config.get("max_completion_tokens", 8192)
    )
    
    # 安全处理响应内容
    content = response.content
    if isinstance(content, list):
        text_parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                text_parts.append(item.get("text", ""))
        script = "".join(text_parts)
    else:
        script = str(content) if content else ""
    
    return ScriptGenOutput(podcast_script=script)
