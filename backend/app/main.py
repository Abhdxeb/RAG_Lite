import sys
import os

app_dir = os.path.dirname(os.path.abspath(__file__)) 
backend_dir = os.path.dirname(app_dir)                 
project_root = os.path.dirname(backend_dir)    

paths_to_add = [project_root, backend_dir, app_dir]
for path in paths_to_add:
    if path not in sys.path:
        sys.path.insert(0, path)

from typing import List, Dict
from fastapi import FastAPI

from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware


from app.models.schemas import SessionInfo, UserInfo, UserCreate, ChatRequest
from app.api.endpoints import router

app = FastAPI(
    title='智能聊天系统',
    description='可以与智能助手进行对话的聊天系统',
    version='1.0.0'
)

conversation_sessions: Dict[str, SessionInfo] = {} #str是session_id
user_list: List[UserInfo] = []

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

frontend_dir = os.path.join(project_root, "frontend").replace('\\', '/')
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
else:
    print(f"前端目录不存在: {frontend_dir}")

if __name__ == "__main__":
    import uvicorn

    print("=" * 50)
    print("聊天系统启动中...")
    print(f"项目根目录: {project_root}")
    print(f"前端目录: {frontend_dir}")
    print("访问地址: http://localhost:8000")
    print("API文档: http://localhost:8000/docs")
    print("健康检查: http://localhost:8000/health")
    print("=" * 50)
    
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)