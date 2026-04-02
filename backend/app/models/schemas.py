#Pydamic数据类型定义文件 文 家

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class UserCreate(BaseModel):
    user_name: str | None
    pass_word: str | None

class UserInfo(BaseModel):
    user_name: str | None = None
    pass_word: str | None = None
    user_id: str | None = None

class ChatRequest(BaseModel):
    user_info: UserInfo
    session_id: str | None = None
    message: str
    
#ChatRequest默认是继续对话的，所以不用增加不必要的判断操作

class SessionInfo(BaseModel):#先做公开的，之后再加用户功能
    user_info: UserInfo
    message_stream: List[Dict[str, Any]]
    create_time: float
    session_id: str

class AgentParam(BaseModel):
    temperature: float | None = Field(default=None, ge=0, le=2)
    seed: int | None = None

class CollectionInfo(BaseModel):
    collection_name: str
    vector_num: int = Field(ge=0)
