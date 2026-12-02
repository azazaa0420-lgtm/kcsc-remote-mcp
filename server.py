import os
from typing import Optional
from fastapi import FastAPI, Query, Request
import httpx

app = FastAPI(title="KCSC Remote MCP Server")

# URL에 apiKey가 없을 때 쓸 기본값(선택 사항)
DEFAULT_KCSC_API_KEY = os.getenv("KCSC_API_KEY", "")


def resolve_api_key(query_api_key: Optional[str], request: Request) -> Optional[str]:
    """URL 쿼리(?apiKey=... 또는 ?key=...)에서 인증키를 꺼내온다."""
    if query_api_key:
        return query_api_key.strip()
    alt_key = request.query_params.get("key")
    if alt_key:
        return alt_key.strip()
    if DEFAULT_KCSC_API_KEY:
        return DEFAULT_KCSC_API_KEY.strip()
    return None


@app.get("/health")
async def health_check():
    """서버가 살아 있는지 확인하는 가벼운 점검 주소"""
    return {"status": "ok", "message": "KCSC 원격 서버가 잘 돌아가고 있어요!"}


@app.get("/check-key")
async def check_key(
    request: Request,
    apiKey: Optional[str] = Query(default=None),
):
    """URL 끝에 붙인 apiKey를 제대로 읽는지 테스트하는 주소"""
    key = resolve_api_key(apiKey, request)
    if not key:
        return {
            "received": False,
            "message": "주소 뒤에 ?apiKey=발급받은키 형태로 키를 붙여 주세요.",
        }

    # 보안을 위해 앞뒤 일부만 보여주기
    masked = f"{key[:4]}...{key[-4:]}" if len(key) > 8 else "****"
    return {
        "received": True,
        "masked_key": masked,
        "message": "인증키를 정상적으로 읽어 왔어요!",
    }


@app.post("/mcp")
async def mcp_endpoint(
    request: Request,
    apiKey: Optional[str] = Query(default=None),
):
    """클로드 커스텀 커넥터가 접속할 MCP 엔드포인트(다음 단계에서 MCP 프로토콜/KCSC 호출 연결)"""
    key = resolve_api_key(apiKey, request)
    body = await request.json()
    method = body.get("method", "")

    if not key:
        return {
            "jsonrpc": "2.0",
            "id": body.get("id"),
            "error": {
                "code": -32001,
                "message": "URL 쿼리에 apiKey가 없습니다. 예: /mcp?apiKey=YOUR_KEY",
            },
        }

    # MCP 연결 확인용 기본 응답(initialize)
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": body.get("id"),
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {
                    "name": "kcsc-remote-mcp",
                    "version": "0.1.0",
                },
                "capabilities": {
                    "tools": {},
                },
            },
        }

    # 도구 목록 요청 응답(tools/list) - 다음 단계에서 KCSC 검색/조회 도구를 추가할 자리
    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": body.get("id"),
            "result": {
                "tools": [],
            },
        }

    return {
        "jsonrpc": "2.0",
        "id": body.get("id"),
        "result": {
            "echo_method": method,
            "key_loaded": True,
        },
    }