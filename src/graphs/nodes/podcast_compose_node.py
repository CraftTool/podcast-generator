# -*- coding: utf-8 -*-
"""
节点⑧: 最终播客合成
组装所有素材生成最终播客结果
"""
import os
import time
import json
import requests
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import PodcastComposeInput, PodcastComposeOutput
from coze_coding_dev_sdk.s3 import S3SyncStorage


def podcast_compose_node(
    state: PodcastComposeInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> PodcastComposeOutput:
    """
    title: 播客合成
    desc: 组装所有素材生成最终播客结果
    integrations: 对象存储
    """
    ctx = runtime.context
    
    # 如果封面图不是对象存储URL，需要转存
    cover_image_url = state.cover_image_url
    if cover_image_url and not cover_image_url.startswith("http"):
        # 本地文件，需要上传
        storage = S3SyncStorage(
            endpoint_url=os.getenv("COZE_BUCKET_ENDPOINT_URL"),
            access_key="",
            secret_key="",
            bucket_name=os.getenv("COZE_BUCKET_NAME"),
            region="cn-beijing"
        )
        
        # 下载图片
        response = requests.get(cover_image_url)
        response.raise_for_status()
        
        timestamp = int(time.time())
        file_key = storage.upload_file(
            file_content=response.content,
            file_name=f"cover/cover_{timestamp}.png",
            content_type="image/png"
        )
        
        cover_image_url = storage.generate_presigned_url(
            key=file_key,
            expire_time=86400 * 30  # 30天有效期
        )
    
    # 构建元数据
    metadata = {
        "source_url": "",
        "script_length": len(state.key_points) if state.key_points else 0,
        "tts_segments": 0,
        "voices_used": ["zh_male_m191", "zh_female_xiaohe"],
        "key_data_count": len(state.key_data) if state.key_data else 0
    }
    
    return PodcastComposeOutput(
        final_title=state.article_title,
        final_podcast_url=state.podcast_audio_url,
        final_cover_image_url=cover_image_url,
        final_key_points=state.key_points[:5] if state.key_points else [],
        final_music_style=state.music_prompt,
        final_metadata=metadata
    )
