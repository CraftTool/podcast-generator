# -*- coding: utf-8 -*-
"""
节点⑦: 封面图生成
根据提示词生成播客封面图
"""
import os
import time
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import CoverGenInput, CoverGenOutput
from coze_coding_dev_sdk import ImageGenerationClient


def cover_gen_node(
    state: CoverGenInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> CoverGenOutput:
    """
    title: 封面图生成
    desc: 根据提示词生成播客封面图
    integrations: 图像生成
    """
    ctx = runtime.context
    
    # 初始化图像生成客户端
    client = ImageGenerationClient(ctx=ctx)
    
    # 生成封面图
    response = client.generate(
        prompt=state.cover_prompt,
        size="2K",
        watermark=False
    )
    
    if not response.success:
        raise Exception(f"封面图生成失败: {response.error_messages}")
    
    # 获取生成的图片URL
    cover_url = response.image_urls[0]
    
    return CoverGenOutput(cover_image_url=cover_url)
