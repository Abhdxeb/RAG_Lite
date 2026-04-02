import sys
current_path = __file__.replace('\\', '/')
backend_path = current_path.replace('/app/core/init_agent.py', '')
sys.path.append(backend_path)

import os
from langchain.agents import create_agent
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import ToolMessage
from langgraph.checkpoint.memory import InMemorySaver

from app.tools.tools_pack import get_weather, get_current_date, bocha_search, vector_query

'''
def typewritter(text:str, delay:float=0.05):
    for char in text:
        print(char, end='',flush=True)
        time.sleep(delay)
'''

def init_agent():
    load_dotenv()
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_API_KEY"] = os.getenv("LANGSMITH_API_KEY", '')
    os.environ["LANGSMITH_PROJECT"] = "test_RAG"
    os.environ["LANGSMITH_ENDPOINT"] = "https://api.smith.langchain.com"

    try:
        DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
        DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        if not DEEPSEEK_API_KEY:
            raise ValueError("DEEPSEEK_API_KEY 未在 .env 中配置")
    except Exception as e:
        raise RuntimeError(f"环境变量配置失败：{str(e)}") from e

#模型基础参数设置
    model = ChatOpenAI(
        model="deepseek-chat",
        api_key=DEEPSEEK_API_KEY,  # type: ignore
        base_url=DEEPSEEK_BASE_URL,
        timeout=300,
        max_retries=3,
        streaming=True,
        temperature=0.3,
        seed=46,
    )

    agent = create_agent(
        model=model,
        #工具配置
        tools=[vector_query],
        #提示词信息
        system_prompt="""你是一个查询小助手，回复时简略一些""",
        checkpointer=InMemorySaver()
    )
    return agent

#直接对话测试程序
if __name__ == "__main__":
    agent = init_agent()
    message = input("请输入你的问题：")
    response = agent.invoke(
        {"messages": [{"role": "user", "content": message}]},
        {"configurable": {"thread_id": "1"}},  
    )
    ai_message = response['messages'][-1].content
    print(ai_message)