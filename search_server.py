# search_server.py
# MCP server tìm kiếm web MIỄN PHÍ, không cần API key (thay cho Tavily).
# Áp dụng các nguyên tắc khi MCP server gọi API bên ngoài:
#   - có timeout, - bắt mọi lỗi và trả về thông báo rõ ràng thay vì làm sập server,
#   - giới hạn độ dài kết quả để không làm tràn context của model.
import asyncio
import html
import re

import httpx
from ddgs import DDGS
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("web_search")

TIMEOUT = 15
USER_AGENT = "Mozilla/5.0 (compatible; mcp-research-agent/1.0)"


@mcp.tool()
async def search(query: str, max_results: int = 5) -> str:
    """Tìm kiếm thông tin mới nhất trên internet (DuckDuckGo).

    Args:
        query: Từ khoá tìm kiếm, ví dụ "giá chung cư Quận 7 2026"
        max_results: Số kết quả tối đa (mặc định 5, tối đa 10)
    """
    max_results = max(1, min(int(max_results), 10))
    try:
        # lấy dư rồi lọc: một số kết quả trả về link tương đối (không mở được)
        ket_qua = await asyncio.to_thread(
            lambda: DDGS().text(query, max_results=max_results * 2, region="vn-vi")
        )
    except Exception as e:
        return f"Lỗi tìm kiếm '{query}': {e}. Thử lại với từ khoá khác hoặc sau ít phút."

    ket_qua = [r for r in (ket_qua or []) if str(r.get("href", "")).startswith("http")][:max_results]

    if not ket_qua:
        return f"Không có kết quả cho '{query}'."

    dong = []
    for i, item in enumerate(ket_qua, 1):
        dong.append(f"[{i}] {item.get('title', '')}")
        dong.append(f"URL: {item.get('href', '')}")
        dong.append(f"Tóm tắt: {item.get('body', '')}")
        dong.append("")
    return "\n".join(dong)


@mcp.tool()
async def fetch_content(url: str, max_length: int = 5000) -> str:
    """Đọc nội dung chính (dạng text) của một trang web, dùng khi cần phân tích sâu một bài viết.

    Args:
        url: Địa chỉ trang web cần đọc (thường lấy từ kết quả của tool search)
        max_length: Số ký tự tối đa trả về (mặc định 5000)
    """
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True,
                                     headers={"User-Agent": USER_AGENT}) as client:
            r = await client.get(url)
            r.raise_for_status()
    except Exception as e:
        return f"Không đọc được trang {url}: {e}"

    text = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", r.text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", html.unescape(text)).strip()
    return text[:max_length] if text else f"Trang {url} không có nội dung văn bản."


if __name__ == "__main__":
    mcp.run(transport="stdio")
