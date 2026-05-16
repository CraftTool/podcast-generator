# -*- coding: utf-8 -*-
"""
节点⑥: TTS语音合成
将双人对话脚本分段合成语音并拼接
"""
import os
import re
import time
import json
import requests
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import TtsSynthesisInput, TtsSynthesisOutput
from coze_coding_dev_sdk import TTSClient
from coze_coding_dev_sdk.s3 import S3SyncStorage


# 声音映射
VOICE_MAP = {
    "Host A": "zh_male_m191_uranus_bigtts",      # 男声 - 云舟
    "Host B": "zh_female_xiaohe_uranus_bigtts"   # 女声 - 晓荷
}


def parse_script(script: str) -> list:
    """
    解析脚本为分段列表
    返回: [{"speaker": "Host A", "text": "..."}, ...]
    支持多种格式:
    - [Host A] ... [Host B] ...
    - 【Host A】 ... 【Host B】 ...
    - 主持人A: ... 主持人B: ...
    - Host A: ... Host B: ...
    """
    segments = []
    
    if not script or not script.strip():
        return segments
    
    # 尝试多种正则模式匹配发言人
    patterns = [
        (r'\[Host\s*[Aa]\]', 'Host A'),
        (r'\[Host\s*[Bb]\]', 'Host B'),
        (r'【Host\s*[Aa]】', 'Host A'),
        (r'【Host\s*[Bb]】', 'Host B'),
        (r'主持人\s*[Aa][：:]', 'Host A'),
        (r'主持人\s*[Bb][：:]', 'Host B'),
        (r'Host\s*[Aa][：:]', 'Host A'),
        (r'Host\s*[Bb][：:]', 'Host B'),
    ]
    
    lines = script.strip().split('\n')
    current_speaker = None
    current_text = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        matched_speaker = None
        match_end = None
        
        # 尝试每种模式
        for pattern, speaker in patterns:
            match = re.match(pattern, line, re.IGNORECASE)
            if match:
                matched_speaker = speaker
                match_end = match.end()
                break
        
        if matched_speaker:
            # 保存之前的分段
            if current_speaker and current_text:
                text = "".join(current_text).strip()
                if text:
                    segments.append({
                        "speaker": current_speaker,
                        "text": text
                    })
            current_speaker = matched_speaker
            current_text = [line[match_end:].strip()] if match_end else []
        elif current_speaker:
            # 继续当前发言人的内容
            current_text.append(line)
    
    # 添加最后一段
    if current_speaker and current_text:
        text = "".join(current_text).strip()
        if text:
            segments.append({
                "speaker": current_speaker,
                "text": text
            })
    
    return segments


def concatenate_audio_files(audio_files: list, output_path: str) -> None:
    """
    使用ffmpeg拼接音频文件
    """
    import subprocess
    
    # 创建文件列表
    list_file = "/tmp/audio_list.txt"
    with open(list_file, 'w') as f:
        for audio_file in audio_files:
            f.write(f"file '{audio_file}'\n")
    
    # 使用ffmpeg合并
    cmd = [
        'ffmpeg', '-y', '-f', 'concat', '-safe', '0',
        '-i', list_file, '-c', 'copy', output_path
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def tts_synthesis_node(
    state: TtsSynthesisInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> TtsSynthesisOutput:
    """
    title: TTS语音合成
    desc: 将双人对话脚本分段合成语音并拼接
    integrations: TTS语音合成, 对象存储
    """
    import logging
    logger = logging.getLogger(__name__)
    
    ctx = runtime.context
    
    # 调试：打印脚本内容
    script_preview = state.podcast_script[:500] if state.podcast_script else "(空)"
    logger.info(f"TTS收到脚本预览: {script_preview}...")
    
    # 解析脚本
    segments = parse_script(state.podcast_script)
    
    logger.info(f"解析出{len(segments)}个分段")
    
    if not segments:
        # 如果解析失败，尝试将整个脚本作为一个分段
        if state.podcast_script and state.podcast_script.strip():
            segments = [{"speaker": "Host A", "text": state.podcast_script.strip()}]
            logger.info("降级处理：将整个脚本作为单段处理")
        else:
            raise ValueError("脚本解析失败，无有效分段")
    
    # 初始化TTS客户端
    tts_client = TTSClient(ctx=ctx)
    
    # 临时存储音频文件
    audio_files = []
    temp_dir = "/tmp/tts_segments"
    os.makedirs(temp_dir, exist_ok=True)
    
    # 逐段合成
    for i, seg in enumerate(segments):
        speaker = seg["speaker"]
        text = seg["text"]
        voice = VOICE_MAP.get(speaker, "zh_female_xiaohe_uranus_bigtts")
        
        # TTS合成
        audio_url, _ = tts_client.synthesize(
            uid=f"podcast_segment_{i}",
            text=text,
            speaker=voice,
            audio_format="mp3"
        )
        
        # 下载到本地
        local_path = os.path.join(temp_dir, f"segment_{i}.mp3")
        response = requests.get(audio_url)
        response.raise_for_status()
        with open(local_path, 'wb') as f:
            f.write(response.content)
        
        audio_files.append(local_path)
    
    # 拼接音频
    timestamp = int(time.time())
    final_path = f"/tmp/podcast_{timestamp}.mp3"
    concatenate_audio_files(audio_files, final_path)
    
    # 上传到对象存储
    storage = S3SyncStorage(
        endpoint_url=os.getenv("COZE_BUCKET_ENDPOINT_URL"),
        access_key="",
        secret_key="",
        bucket_name=os.getenv("COZE_BUCKET_NAME"),
        region="cn-beijing"
    )
    
    with open(final_path, 'rb') as f:
        file_key = storage.upload_file(
            file_content=f.read(),
            file_name=f"podcast/podcast_{timestamp}.mp3",
            content_type="audio/mpeg"
        )
    
    # 生成访问URL
    podcast_url = storage.generate_presigned_url(
        key=file_key,
        expire_time=86400 * 7  # 7天有效期
    )
    
    return TtsSynthesisOutput(podcast_audio_url=podcast_url)
