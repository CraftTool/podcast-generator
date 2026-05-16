# -*- coding: utf-8 -*-
"""
节点①: URL内容抓取
使用Fetch URL技能提取文章内容和标题
"""
import os
import json
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import ContentFetchInput, ContentFetchOutput
from coze_coding_dev_sdk.fetch import FetchClient


def content_fetch_node(
    state: ContentFetchInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> ContentFetchOutput:
    """
    title: URL内容抓取
    desc: 从文章URL中提取标题和内容
    integrations: Fetch URL
    """
    ctx = runtime.context
    
    # 初始化Fetch客户端（使用custom_headers支持mock模式）
    custom_headers = {"x-run-mode": "test_run"}
    client = FetchClient(ctx=ctx, custom_headers=custom_headers)
    
    # 抓取URL内容
    response = client.fetch(url=state.article_url)
    
    if response.status_code != 0:
        raise Exception(f"URL抓取失败: {response.status_message}")
    
    # 提取文本内容
    text_parts = []
    for item in response.content:
        if item.type == "text" and item.text:
            text_parts.append(item.text)
    
    article_content = "\n".join(text_parts)
    article_title = response.title or "AI播客"
    
    return ContentFetchOutput(
        article_content=article_content,
        article_title=article_title
    )
