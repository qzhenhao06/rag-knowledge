"""将现有 RAG 流式回答包装为 SSE。"""

import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from chat.dao.ChatDao import save_conversation_result
from chat.service import ChatService
from chat.service.HistoryService import conversation_log, owns_conversation
from common.AuthUtil import get_current_user


chat_router = APIRouter()


@chat_router.get("/chat")
def chat(question: str, historyId: int = 0, username: str = Depends(get_current_user)):
    """用户输入问题，会话ID，用户标识"""
    if not question.strip() or historyId < 0:
        raise HTTPException(status_code=400, detail="问题或 historyId 无效")
    history = []
    if historyId and not owns_conversation(username, historyId):
        raise HTTPException(status_code=404, detail="会话不存在")
    if historyId:
        history = conversation_log(username, historyId)["data"]

    async def generate():
        """把rag回答变成sse"""
        answer = ""
        try:
            # 同步 RAG 生成器放在线程中取下一段；客户端断开时异步任务可及时取消。
            stream = ChatService.chat_stream(question, history)
            while True:
                chunk = await asyncio.to_thread(next, stream, None)
                if chunk is None:
                    break
                answer += chunk
                yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
            if not answer.strip():
                raise ValueError("模型没有生成回答")

            # 只在完整输出后保存；断开连接会取消生成任务，不写入未完成回答。
            await asyncio.sleep(0)
            new_id = save_conversation_result(question, username, historyId, answer)
            conversation_id = historyId or new_id
            yield f"data: {json.dumps({'content': '[DONE]', 'historyId': conversation_id})}\n\n"
        except Exception as error:
            print("聊天生成或保存失败：", type(error).__name__)
            yield f"data: {json.dumps({'error': '聊天生成失败，请稍后重试'}, ensure_ascii=False)}\n\n"

    #像浏览器返回流式响应
    return StreamingResponse(generate(), media_type="text/event-stream")
