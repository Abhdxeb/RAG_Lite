# RAG 核心引擎 - 整合检索和生成流程 文

import sys
current_path = __file__.replace('\\', '/')
backend_path = current_path.replace('/app/core/stream_chat_with_agent.py', '')
sys.path.append(backend_path)

import json
import time
from typing import Any

from app.models.schemas import SessionInfo, UserInfo
import app.database.database as database

async def stream_chat_with_agent(session_id: str, user_info: UserInfo, inited_agent: Any, message: str):  #这里用Any是为了兼容数据类型，实际有隐患，后面改
    try:
        if session_id not in database.conversation_sessions:
            database.conversation_sessions[session_id] = SessionInfo(
                user_info=user_info, 
                message_stream=[], 
                create_time=time.time(), 
                session_id=session_id)
        session_info = database.conversation_sessions[session_id]
  
        session_info.message_stream.append({"role": "user", "content": message})
        yield f"data: {json.dumps({'type': 'start', 'session_id': session_id})}\n\n"#开始流式对话
        
        input_messages = [{"role": "user", "content": message}]

        full_response = ""

        async for msg, metadata in inited_agent.astream(
                {"messages": input_messages},
                stream_mode="messages",
                config={"configurable": {"thread_id": session_id}}  # 关键字参数
            ):
                if msg.type == "AIMessageChunk" and msg.content:
                    full_response += msg.content
                    yield f"data: {json.dumps({'type': 'chunk', 'content': msg.content})}\n\n"
                elif msg.type == "tool_call":
                    tool_name = getattr(msg, 'name', 'unknown')
                    yield f"data: {json.dumps({'type': 'tool_start', 'tool': tool_name})}\n\n"
                elif msg.type == "tool":
                    yield f"data: {json.dumps({'type': 'tool_result', 'tool': msg.name, 'content': msg.content})}\n\n"

        session_info.message_stream.append({"role": "agent", "content": full_response})
        yield f"data: {json.dumps({'type': 'complete', 'session_id': session_id})}\n\n"

    except Exception as e:
        yield f"data: {json.dumps(dict(type='error',session_id=session_id,error=str(e)))}\n\n"

