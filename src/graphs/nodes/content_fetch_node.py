# -*- coding: utf-8 -*-
"""
节点①: URL内容抓取
使用Fetch URL技能提取文章内容和标题
支持WebSearch作为fallback方案
"""
import logging
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import ContentFetchInput, ContentFetchOutput
from coze_coding_dev_sdk.fetch import FetchClient
from coze_coding_dev_sdk import SearchClient

logger = logging.getLogger(__name__)


def content_fetch_node(
    state: ContentFetchInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> ContentFetchOutput:
    """
    title: URL内容抓取
    desc: 从文章URL中提取标题和内容，支持Fetch URL和Web Search两种方式
    integrations: Fetch URL, Web Search
    """
    ctx = runtime.context
    url = state.article_url.strip()
    
    # 补全URL协议
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    
    logger.info(f"开始抓取URL: {url}")
    
    # 方案一：使用Fetch URL服务
    try:
        custom_headers = {"x-run-mode": "test"}
        fetch_client = FetchClient(ctx=ctx, custom_headers=custom_headers)
        response = fetch_client.fetch(url=url)
        
        if response.status_code == 0:
            # 提取文本内容
            text_parts = []
            for item in response.content:
                if hasattr(item, 'type') and item.type == "text" and item.text:
                    text_parts.append(item.text)
            
            article_content = "\n".join(text_parts)
            article_title = response.title or extract_title_from_url(url)
            
            logger.info(f"Fetch成功: 标题={article_title}, 内容长度={len(article_content)}")
            
            return ContentFetchOutput(
                article_content=article_content,
                article_title=article_title
            )
        else:
            logger.warning(f"Fetch返回错误: {response.status_message}")
            
    except Exception as e:
        logger.warning(f"Fetch服务异常: {str(e)}")
    
    # 方案二：使用Web Search作为fallback
    logger.info("尝试使用Web Search作为fallback方案")
    try:
        search_client = SearchClient(ctx=ctx)
        
        # 从URL提取搜索关键词
        search_query = extract_search_query(url)
        
        response = search_client.web_search_with_summary(
            query=search_query,
            count=5
        )
        
        if response.web_items and len(response.web_items) > 0:
            # 使用搜索结果构建内容
            content_parts = []
            for item in response.web_items:
                if hasattr(item, 'snippet') and item.snippet:
                    content_parts.append(f"【{item.title}】\n{item.snippet}")
                if hasattr(item, 'summary') and item.summary:
                    content_parts.append(f"【摘要】{item.summary}")
            
            article_content = "\n\n".join(content_parts)
            article_title = response.web_items[0].title if response.web_items else extract_title_from_url(url)
            
            logger.info(f"WebSearch成功: 标题={article_title}, 结果数={len(response.web_items)}")
            
            return ContentFetchOutput(
                article_content=article_content,
                article_title=article_title
            )
        else:
            logger.error("WebSearch也无结果")
            raise Exception("URL抓取失败: Fetch URL和Web Search均无法获取内容")
            
    except Exception as e:
        error_msg = str(e)
        logger.error(f"内容抓取失败: {error_msg}")
        raise Exception(f"URL抓取失败: {error_msg}")


def extract_title_from_url(url: str) -> str:
    """从URL中提取标题"""
    try:
        # 从URL路径中提取关键词
        from urllib.parse import urlparse
        path = urlparse(url).path
        if path and path != '/':
            # 移除首尾斜杠，分割路径，取最后一部分
            parts = path.rstrip('/').split('/')
            if parts:
                title = parts[-1]
                # 移除文件扩展名
                if '.' in title:
                    title = title.rsplit('.', 1)[0]
                # 格式化标题
                title = title.replace('-', ' ').replace('_', ' ').title()
                return title or "AI播客"
        return "AI播客"
    except Exception:
        return "AI播客"


def extract_search_query(url: str) -> str:
    """从URL中提取搜索关键词"""
    try:
        from urllib.parse import urlparse, unquote
        parsed = urlparse(url)
        # 尝试从域名和路径提取关键词
        domain = parsed.netloc.replace('www.', '').split('.')[0]
        path = unquote(parsed.path).replace('/', ' ')
        # 移除扩展名和特殊字符
        query = f"{domain} {path}"
        query = ' '.join(word for word in query.split() if word and not word.startswith('.'))
        return query if query.strip() else "AI 人工智能"
    except Exception:
        return "AI 人工智能"
