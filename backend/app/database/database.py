import sys
current_path = __file__.replace('\\', '/')
backend_path = current_path.replace('/app/database/database.py', '')
sys.path.append(backend_path)

from typing import Dict, List

from app.models.schemas import SessionInfo, ChatRequest, UserInfo

conversation_sessions: Dict[str, SessionInfo] = {} #str是session_id
user_list: List[UserInfo] = []

#SQL数据库先不开发了吧，目前实现完整的聊天功能是目的