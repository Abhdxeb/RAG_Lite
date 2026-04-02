#所有API端点定义 - 如/query, /upload, /search等   家

from fastapi.responses import StreamingResponse, FileResponse
from fastapi import APIRouter, HTTPException, Response
from typing import List, Dict, Any
import os
import sys
import uuid
import json
import shutil
from fastapi import File, UploadFile
from pydantic import Field

current_dir = os.path.dirname(os.path.abspath(__file__)) 
app_dir = os.path.dirname(current_dir) 
backend_dir = os.path.dirname(app_dir)                 
project_root = os.path.dirname(backend_dir)    

paths_to_add = [project_root, backend_dir, app_dir]
for path in paths_to_add:
    if path not in sys.path:
        sys.path.insert(0, path)

from app.models.schemas import SessionInfo, UserInfo, UserCreate, ChatRequest, AgentParam, CollectionInfo
import app.database.database as database
from app.core.init_agent import init_agent
from app.core.stream_chat_with_agent import stream_chat_with_agent
from scripts.process_document import process_vector_saving, deleted_data_clear, failed_data_clear
from scripts.traverse_files import traverse_files
from scripts.change_prompt import change_agent_prompt, change_agent_param, change_tool_prompt, change_vector_query_collection
from scripts.get_collection_list import get_all_collections_info

router = APIRouter()

#初始化智能体，本来准备放到main里面，结果发现放到这里更方便
try:
    agent = init_agent()
    print("智能体初始化成功")
except Exception as e:
    print(f"智能体初始化失败: {e}")
    agent = None

frontend_dir = os.path.join(project_root, "frontend")

#前端主页面
@router.get("/")
async def serve_frontend():
    index_path = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "前端文件未找到，请检查 frontend 目录"}

#健康检查
@router.get("/health")
async def health_check():
    return {
        "status": "running",
        "agent_initialized": agent is not None,
        "frontend_available": os.path.exists(frontend_dir)
    }

# 聊天流的创建，此时也包含会话的创建
@router.post('/chat-stream')
async def stream_chat(request: ChatRequest):
    session_id = request.session_id or str(uuid.uuid4())
    try:
        if session_id:
            return StreamingResponse(
                stream_chat_with_agent(
                    session_id=session_id,
                    user_info=request.user_info,
                    inited_agent=agent,
                    message=request.message
                ),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "X-Accel-Buffering": "no",
                }
            )
        else:
            return f"data: {json.dumps({'type': 'error', 'error':'session_id could not be empty'})}\n\n"
    except Exception as e:
         async def generate_error():
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"
    return StreamingResponse(generate_error(), media_type="text/event-stream")

# 查询特定的会话
@router.get('/session/{session_id}', response_model=SessionInfo)
async def get_session(session_id: str, user_id: str | None = None):
    """获取特定会话，需要验证用户权限"""
    if session_id not in database.conversation_sessions:
        raise HTTPException(status_code=404, detail="session not found")
    
    session_info = database.conversation_sessions[session_id]
    
    if user_id:
        if not hasattr(session_info, 'user_info') or not session_info.user_info:
            raise HTTPException(status_code=403, detail="session has no user info")
        
        if session_info.user_info.user_id != user_id:
            raise HTTPException(status_code=403, detail="access denied")

    if not hasattr(session_info, 'session_id') or not session_info.session_id:
        session_info.session_id = session_id
    return session_info

# 得到所有会话信息
@router.get('/sessions', response_model=List[SessionInfo])
async def get_sessions_list(user_id: str | None = None):
    if not user_id:
        # 如果没有提供user_id，返回空列表（避免返回所有会话）
        return []
    user_sessions = []
    for session_id, session_info in database.conversation_sessions.items():
        if hasattr(session_info, 'user_info') and session_info.user_info:
            if session_info.user_info.user_id == user_id:
                if not hasattr(session_info, 'session_id') or not session_info.session_id:
                    session_info.session_id = session_id
                user_sessions.append(session_info)
    return user_sessions

# 删除会话
@router.delete('/sessions/{session_id}')
async def delete_session(session_id: str, user_id: str | None = None):
    if session_id not in database.conversation_sessions:
        raise HTTPException(status_code=404, detail="session not found")
    
    session_info = database.conversation_sessions[session_id]
    
    if user_id:
        if not hasattr(session_info, 'user_info') or not session_info.user_info:
            raise HTTPException(status_code=403, detail="session has no user info")
        
        if session_info.user_info.user_id != user_id:
            raise HTTPException(status_code=403, detail="access denied")
    
    del database.conversation_sessions[session_id]
    return {'message': 'session deleted'}

# 得到所有用户信息
@router.get('/users', response_model=List[UserInfo])
async def get_users():
    return database.user_list

# 得到特定用户信息
@router.get('/users/{user_id}', response_model=UserInfo)
async def get_user(user_id: str):
    for user in database.user_list:
        if user.user_id == user_id:
            return user
    raise HTTPException(status_code=404, detail="user not found")

# 添加用户
@router.post('/users')
async def create_user(user_info: UserCreate):
    
    for user in database.user_list:
        if user.user_name == user_info.user_name:
            raise HTTPException(status_code=400, detail="user already exists")
    
    new_user = UserInfo(
        user_name=user_info.user_name,
        pass_word=user_info.pass_word,
        user_id=str(uuid.uuid4()),
    )
    database.user_list.append(new_user)
    return {'message': 'user created', 'user_id': new_user.user_id}

# 用户信息更新
@router.put('/users/{user_id}')
async def update_user(user_id: str, user_info: UserInfo):
    
    for user in database.user_list:
        if user.user_id == user_id:
            user.pass_word = user_info.pass_word
            user.user_name = user_info.user_name
            # 更新会话中的用户信息
            for session in database.conversation_sessions.values():
                if session.user_info.user_id == user_id:
                    session.user_info.user_name = user_info.user_name
                    session.user_info.pass_word = user_info.pass_word
            return {'message': 'user updated'}
    raise HTTPException(status_code=404, detail="user not found")

# 删除用户
@router.delete('/users/{user_id}')
async def delete_user(user_id: str):
    
    for i, user in enumerate(database.user_list):
        if user.user_id == user_id:
            del database.user_list[i]
            return {'message': 'user deleted'}
    raise HTTPException(status_code=404, detail="user not found")

# 向量化数据库的部分

# 将raw_data处理为processed_data并上传向量到文件夹
@router.post('/upload_vectors')
async def upload_vectors(specified_collection_name: str | None = None):
    upload_data_dir = process_vector_saving(specified_collection_name=specified_collection_name)
    return {'message': 'uploaded vectors', 'vector_saving_info': upload_data_dir}

# 将文件上传到raw_data
@router.post("/upload_files")
async def upload_files(files: List[UploadFile] = File(...)):
    raw_data_dir = os.path.join(project_root, "backend", "data", "raw_data")
    os.makedirs(raw_data_dir, exist_ok=True)
    
    saved_files = []
    errors = []
    
    for file in files:
        try:
            # 安全处理文件名，避免路径遍历攻击
            filename = file.filename
            if filename:
                file_path = os.path.join(raw_data_dir, filename)
            
                # 保存文件
                with open(file_path, "wb") as buffer:
                    shutil.copyfileobj(file.file, buffer)
                
                saved_files.append(filename)
            else:
                raise Exception
        except Exception as e:
            errors.append({"file": file.filename, "error": str(e)})
        finally:
            file.file.close()
    
    return {
        "message": f"成功上传 {len(saved_files)} 个文件",
        "saved_files": saved_files,
        "errors": errors
    }

# 得到用户的所有会话
@router.get('/user-sessions/{user_id}')
async def get_user_sessions(user_id: str):
    for user in database.user_list:
        if user_id == user.user_id:
            user_sessions_list = [
                key for key, value in database.conversation_sessions.items() 
                if value.user_info.user_id == user_id
            ]
            return user_sessions_list
    
    raise HTTPException(status_code=404, detail='user not found')

#得到所有未处理数据的列表
@router.get('/raw_data')
async def get_raw_data_list():
    raw_data_dir = os.path.join(project_root, "backend", "data", "raw_data")
    return traverse_files(raw_data_dir, True)

#得到所有已处理信息的列表(我写的deleted, 是已经处理的, 别搞错了)
@router.get('/deleted_data')
async def get_deleted_data_list():
    deleted_data_dir = os.path.join(project_root, "backend", "data", "deleted_data")
    return traverse_files(deleted_data_dir, True)

#得到所有处理失败的信息的列表
@router.get('/failed_data')
async def get_failed_data_list():
    failed_data_dir = os.path.join(project_root, "backend", "data", "failed_data")
    return traverse_files(failed_data_dir, True)

#得到agent的提示词信息的字符串
@router.get('/agent_prompt')
async def get_agent_prompt():
    return change_agent_prompt()

#改变提示词信息为new_prompt
@router.post('/agent_prompt/{new_prompt}')
async def change_prompt(new_prompt: str):
    result = change_agent_prompt(new_prompt)
    print(result)
    return result

#重新初始化agent
@router.get('/init_agent')
async def reinit_agent():
    global agent
    agent = init_agent()
    return Response(status_code=200)

#删除deleted_data文件夹内所有文件
@router.delete('/deleted_data/clear')
async def clear_deleted_data():
    return deleted_data_clear()

#删除failed_data文件夹内的所有文件
@router.delete('/failed_data/clear')
async def clear_failed_data():
    return failed_data_clear()

#查询temperature参数位置
@router.get('/agent_param')
async def get_agent_param():
    return change_agent_param()

#更改agent参数, 这个返回的是更改后的值,其中new_temperature为0到2的float或None, 为None时则不变(默认值), new_seed为int或None, 为None时, 为-1时为随机数, 为0或者None时为不变(默认值)
@router.post("/agent_param/change_agent_param")
async def change_param(agent_param: AgentParam):
    result = change_agent_param(agent_param)
    return result

#获取知识库工具的提示词信息, 返回字符串
@router.get('/knowledge_prompt')
async def get_knowledge_prompt():
    result = change_tool_prompt("vector_query")
    return result

#更改知识库提示词信息, 更改为new_knowledge_prompt, 返回更新成功信息字符串
@router.post('/knowledge_prompt/{new_knowledge_prompt}')
async def change_knowledge_prompt(new_knowledge_prompt: str):
    result = change_tool_prompt("vector_query", new_knowledge_prompt)
    return result

#获取所有milvus数据库的collection名称与它们所含的向量数量
@router.get('/collection_list', response_model=List[CollectionInfo])
async def get_collection_list():
    result = get_all_collections_info()
    return result

#获取当前使用的集合名称
@router.get('/collection_now')
async def get_collection_name():
    return change_vector_query_collection()

#更改当前使用的集合名称, 返回更改结果
@router.post('/collection_now/{new_collection_name}')
async def change_collection_now(new_collection_name: str):
    result = change_vector_query_collection(new_collection_name)
    return result

#防止图标请求返回404
@router.get("/favicon.ico")
async def favicon_empty():
    return Response(status_code=200)