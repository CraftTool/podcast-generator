# -*- coding: utf-8 -*-
"""
节点③: 金句与关键数据提取
从文章中提取金句和关键数据点
"""
import os
import json
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import KeyPointsInput, KeyPointsOutput
from coze_coding_dev_sdk import LLMClient
from langchain_core.messages import HumanMessage


def key_points_node(
    state: KeyPointsInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> KeyPointsOutput:
    """
    title: 金句提取
    desc: 从文章中提取金句和关键数据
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
    user_prompt = up.format(content=state.article_content)
    
    # 调用LLM
    client = LLMClient(ctx=ctx)
    messages = [HumanMessage(content=user_prompt)]
    
    response = client.invoke(
        messages=messages,
        model=llm_config.get("model", "doubao-seed-2-0-lite-260215"),
        temperature=llm_config.get("temperature", 0.3),
        max_completion_tokens=llm_config.get("max_completion_tokens", 4096)
    )
    
    # 安全处理响应内容
    content = response.content
    if isinstance(content, list):
        text_parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                text_parts.append(item.get("text", ""))
        result_text = "".join(text_parts)
    else:
        result_text = str(content) if content else ""
    
    # 解析JSON响应
    key_points = []
    key_data = []
    
    try:
        data = json.loads(result_text)
        key_points = data.get("key_points", [])
        key_data = data.get("key_data", [])
    except (json.JSONDecodeError, Exception):
        # 如果解析失败，按行分割
        for line in result_text.strip().split('\n'):
            if line.strip():
                key_points.append(line.strip())
    
    return KeyPointsOutput(
        key_points=key_points if key_points else [result_text[:500]],
        key_data=key_data
    )
