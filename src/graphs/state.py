# -*- coding: utf-8 -*-
"""
AI 播客生成器 - 状态定义
包含全局状态、图输入输出、节点输入输出
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class GlobalState(BaseModel):
    """全局状态定义"""
    # 输入
    article_url: str = Field(default="", description="文章URL")
    # 节点①产出
    article_content: str = Field(default="", description="文章内容")
    article_title: str = Field(default="", description="文章标题")
    # 节点②产出
    podcast_script: str = Field(default="", description="双人对话播客脚本")
    # 节点③产出
    key_points: List[str] = Field(default_factory=list, description="金句列表")
    key_data: List[Dict[str, Any]] = Field(default_factory=list, description="关键数据列表")
    # 节点④产出
    music_prompt: str = Field(default="", description="背景音乐生成提示词")
    # 节点⑤产出
    cover_prompt: str = Field(default="", description="封面图生成提示词")
    # 节点⑥产出
    podcast_audio_url: str = Field(default="", description="播客音频URL")
    # 节点⑦产出
    cover_image_url: str = Field(default="", description="封面图片URL")
    # 最终产出
    final_title: str = Field(default="", description="最终播客标题")
    final_podcast_url: str = Field(default="", description="最终播客音频URL")
    final_cover_image_url: str = Field(default="", description="最终封面图片URL")
    final_key_points: List[str] = Field(default_factory=list, description="最终关键金句")
    final_music_style: str = Field(default="", description="最终背景音乐风格")
    final_metadata: Dict[str, Any] = Field(default_factory=dict, description="最终元数据")


class GraphInput(BaseModel):
    """工作流输入"""
    article_url: str = Field(..., description="待转换的文章URL")


class GraphOutput(BaseModel):
    """工作流输出"""
    title: str = Field(default="", description="播客标题")
    podcast_url: str = Field(default="", description="播客音频URL")
    cover_image_url: str = Field(default="", description="封面图片URL")
    key_points: List[str] = Field(default_factory=list, description="关键金句")
    music_style: str = Field(default="", description="背景音乐风格描述")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")


# ============ 节点①: URL内容抓取 ============
class ContentFetchInput(BaseModel):
    """URL内容抓取节点输入"""
    article_url: str = Field(..., description="待抓取的文章URL")


class ContentFetchOutput(BaseModel):
    """URL内容抓取节点输出"""
    article_content: str = Field(..., description="提取的文章内容")
    article_title: str = Field(..., description="文章标题")


# ============ 节点②: 脚本生成 ============
class ScriptGenInput(BaseModel):
    """脚本生成节点输入"""
    article_content: str = Field(..., description="文章内容")
    article_title: str = Field(..., description="文章标题")


class ScriptGenOutput(BaseModel):
    """脚本生成节点输出"""
    podcast_script: str = Field(..., description="双人对话播客脚本")


# ============ 节点③: 金句提取 ============
class KeyPointsInput(BaseModel):
    """金句提取节点输入"""
    article_content: str = Field(..., description="文章内容")


class KeyPointsOutput(BaseModel):
    """金句提取节点输出"""
    key_points: List[str] = Field(..., description="金句列表")
    key_data: List[Dict[str, Any]] = Field(default_factory=list, description="关键数据列表")


# ============ 节点④: 音乐提示词生成 ============
class MusicPromptInput(BaseModel):
    """音乐提示词生成节点输入"""
    article_content: str = Field(..., description="文章内容")
    article_title: str = Field(..., description="文章标题")


class MusicPromptOutput(BaseModel):
    """音乐提示词生成节点输出"""
    music_prompt: str = Field(..., description="背景音乐生成提示词")


# ============ 节点⑤: 封面提示词生成 ============
class CoverPromptInput(BaseModel):
    """封面提示词生成节点输入"""
    article_content: str = Field(..., description="文章内容")
    article_title: str = Field(..., description="文章标题")


class CoverPromptOutput(BaseModel):
    """封面提示词生成节点输出"""
    cover_prompt: str = Field(..., description="封面图生成提示词")


# ============ 节点⑥: TTS合成 ============
class TtsSynthesisInput(BaseModel):
    """TTS合成节点输入"""
    podcast_script: str = Field(..., description="双人对话播客脚本")


class TtsSynthesisOutput(BaseModel):
    """TTS合成节点输出"""
    podcast_audio_url: str = Field(..., description="合成的播客音频URL")


# ============ 节点⑦: 封面生成 ============
class CoverGenInput(BaseModel):
    """封面生成节点输入"""
    cover_prompt: str = Field(..., description="封面图生成提示词")


class CoverGenOutput(BaseModel):
    """封面生成节点输出"""
    cover_image_url: str = Field(..., description="生成的封面图片URL")


# ============ 节点⑧: 最终合成 ============
class PodcastComposeInput(BaseModel):
    """最终合成节点输入"""
    article_title: str = Field(..., description="文章标题")
    podcast_audio_url: str = Field(..., description="播客音频URL")
    cover_image_url: str = Field(..., description="封面图片URL")
    key_points: List[str] = Field(default_factory=list, description="关键金句")
    key_data: List[Dict[str, Any]] = Field(default_factory=list, description="关键数据")
    music_prompt: str = Field(default="", description="音乐风格描述")


class PodcastComposeOutput(BaseModel):
    """最终合成节点输出"""
    final_title: str = Field(..., description="最终播客标题")
    final_podcast_url: str = Field(..., description="最终播客音频URL")
    final_cover_image_url: str = Field(..., description="最终封面图片URL")
    final_key_points: List[str] = Field(default_factory=list, description="最终关键金句")
    final_music_style: str = Field(default="", description="最终背景音乐风格")
    final_metadata: Dict[str, Any] = Field(default_factory=dict, description="最终元数据")
