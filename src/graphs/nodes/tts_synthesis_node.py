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
    "Host B": "zh_female_xiaohe_uranus_bigtts",   # 女声 - 晓荷
    "HOST_A": "zh_male_m191_uranus_bigtts",       # 男声 - 大写格式
    "HOST_B": "zh_female_xiaohe_uranus_bigtts"    # 女声 - 大写格式
}


def normalize_speaker(speaker: str) -> str:
    """标准化发言人名称"""
    if not speaker:
        return "Host A"
    speaker_upper = speaker.upper()
    if "HOST_A" in speaker_upper or "A" in speaker_upper:
        return "Host A"
    elif "HOST_B" in speaker_upper or "B" in speaker_upper:
        return "Host B"
    return "Host A"


def parse_script(script: str) -> list:
    """
    解析脚本为分段列表
    返回: [{"speaker": "Host A", "text": "..."}, ...]
    
    支持的脚本格式:
    - [HOST_A] ... [HOST_B] ... (大写格式)
    - [Host A] ... [Host B] ... (标准格式)
    - **老陈**：... **小宇**：... (加粗格式)
    - 主持人A: ... 主持人B: ...
    - 老陈：... 小宇：...
    
    关键处理:
    - 过滤人物介绍段落
    - 去除每句话前的角色名（如"小夏，xxxx"→"xxxx"）
    """
    segments = []
    
    if not script or not script.strip():
        return segments
    
    # 清理脚本：移除markdown代码块标记和标题
    lines = script.strip().split('\n')
    cleaned_lines = []
    in_intro_section = False
    
    for line in lines:
        stripped = line.strip()
        
        # 跳过人物介绍段落
        if re.match(r'^#{1,3}\s*(人物|角色|介绍|简介|Profile|Cast)', stripped):
            in_intro_section = True
            continue
        if in_intro_section:
            # 人物介绍段落遇到空行或下一个标题结束
            if not stripped or re.match(r'^#{1,6}\s+', stripped):
                in_intro_section = False
            else:
                continue
        
        # 跳过markdown标题行
        if re.match(r'^#{1,6}\s+', stripped):
            continue
        # 跳过空行和分隔线
        if re.match(r'^---+$', stripped) or not stripped:
            continue
        cleaned_lines.append(line)
    
    script = '\n'.join(cleaned_lines)
    
    # 第一步：统一发言人标签格式
    # 处理 [HOST_A] [HOST_B] 大写格式
    script = re.sub(r'\[HOST_A\]', '[__HOST_A__]', script, flags=re.IGNORECASE)
    script = re.sub(r'\[HOST_B\]', '[__HOST_B__]', script, flags=re.IGNORECASE)
    # 处理 [Host A] [Host B] 标准格式
    script = re.sub(r'\[Host\s*[Aa]\]', '[__HOST_A__]', script, flags=re.IGNORECASE)
    script = re.sub(r'\[Host\s*[Bb]\]', '[__HOST_B__]', script, flags=re.IGNORECASE)
    # 处理 **老陈**：**小宇**：加粗格式
    script = re.sub(r'\*\*老陈\*\*[：:]?\s*', '[__HOST_A__]', script)
    script = re.sub(r'\*\*小宇\*\*[：:]?\s*', '[__HOST_B__]', script)
    # 处理 主持人A: 主持人B: 格式
    script = re.sub(r'主持人\s*[Aa]\s*[：:]\s*', '[__HOST_A__]', script)
    script = re.sub(r'主持人\s*[Bb]\s*[：:]\s*', '[__HOST_B__]', script)
    # 处理 老陈：小宇： 纯名字格式
    script = re.sub(r'老陈[：:]\s*', '[__HOST_A__]', script)
    script = re.sub(r'小宇[：:]\s*', '[__HOST_B__]', script)
    # 处理 老陈： 小宇： 带空格格式
    script = re.sub(r'老陈\s*[：:]\s*', '[__HOST_A__]', script)
    script = re.sub(r'小宇\s*[：:]\s*', '[__HOST_B__]', script)
    
    # 按发言人标签拆分
    parts = re.split(r'\[__(?:HOST_[AB])__\]', script)
    
    current_speaker = None
    for part in parts:
        part = part.strip()
        if not part:
            continue
        
        # 提取文本内容（移除可能的旁白和括号内容）
        text = re.sub(r'\([^)]*\)', '', part).strip()  # 移除括号旁白
        text = re.sub(r'【[^】]*】', '', text).strip()  # 移除方括号旁白
        text = re.sub(r'\*([^*]+)\*', r'\1', text).strip()  # 移除星号
        text = re.sub(r'#\s*', '', text).strip()  # 移除#号
        text = text.strip()
        
        # 去除残留的角色名前缀（如"小夏，xxxx"中的"小夏，"）
        # 匹配：名字 + ，或 ：或 说（道、问、答）
        text = re.sub(r'^[老中大小李王张刘陈杨黄周吴郑何胡郭林高徐孙朱马唐董罗邓彭于曾程梁董苏卢潘贾魏姜崔白江汪苏谭郝孔邵史万康郝龚\s]{2,5}[，：:,，]\s*', '', text)
        text = re.sub(r'^[老中大小李王张刘陈杨黄周吴郑何胡郭林高徐孙朱马唐董罗邓彭于曾程梁董苏卢潘贾魏姜崔白江汪苏谭郝孔邵史万康郝龚\s]{2,5}\s*(说|道|问|答|道|喊|叹道)\s*[,:，:]\s*', '', text)
        
        # 清理多余的标点和空白
        text = re.sub(r'^[，,\s]+', '', text)  # 去除开头的逗号空格
        text = re.sub(r'\s+', ' ', text)  # 合并空格
        text = text.strip()
        
        if not text:
            continue
        
        # 确定发言人（基于位置）
        if current_speaker is None:
            current_speaker = "Host A"
        else:
            # 交替切换发言人
            current_speaker = "Host B" if current_speaker == "Host A" else "Host A"
        
        # 分割长文本为多个分段（每段不超过200字）
        max_chars = 200
        if len(text) > max_chars:
            # 按句子分割
            sentences = re.split(r'[。！？\.\!\?]', text)
            current_text = ""
            for sentence in sentences:
                sentence = sentence.strip()
                if not sentence:
                    continue
                if len(current_text) + len(sentence) + 1 <= max_chars:
                    current_text += sentence + "。"
                else:
                    if current_text:
                        segments.append({
                            "speaker": current_speaker,
                            "text": current_text.strip()
                        })
                        # 交替切换发言人
                        current_speaker = "Host B" if current_speaker == "Host A" else "Host A"
                    current_text = sentence + "。"
            if current_text.strip():
                segments.append({
                    "speaker": current_speaker,
                    "text": current_text.strip()
                })
        else:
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
