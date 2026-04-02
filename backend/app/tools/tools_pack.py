import requests
import sys
import os
from  dotenv import load_dotenv
from langchain.tools import tool
import datetime

current_dir = os.path.dirname(os.path.abspath(__file__))
backend_path = os.path.dirname(current_dir)
sys.path.append(backend_path)

from scripts import search_files
from config import vectory_query_collections

@tool
def vector_query(query:str, count: int):
    #tool_name: vector_query
    """
    在数据库中搜索与query最相似的文本片段
    :param query: 查询内容
    :param count: 返回结果数量, 根据问题选择
    :return:返回json格式搜索结果.
    """
    return search_files(messages=query, collection_names=vectory_query_collections, top_k=count)

@tool
def bocha_search(query:str, summary:int, count:int ):
    #tool_name: bocha_search
    """
    从博查搜索网页信息和网页链接
    :param query:要搜索的内容
    :param summary:是否要摘要:1为是,0为否
    :param count:返回的结果条数,根据问题选择
    :return: 返回json格式搜索结果
    """
    bicha_url = "https://api.bochaai.com/v1/web-search"
    bocha_api_key = os.getenv("BOCHA_SEARCH_API_KEY")
    headers = {
        "Authorization": f"Bearer {bocha_api_key}",
        "Content-Type": "application/json"
    }
    params = {
        "query":query,
        "freshness":"nolimit",
        "summary":"true" if summary==1 else "false",
        "count":count,
    }
    try:
        resp = requests.post(bicha_url,headers=headers,json=params)
        data = resp.json()
        #print(f"(已搜索{count}个网页)")#test
        return data
    except Exception as e:
        return f"请求失败: {str(e)}"

load_dotenv()
@tool
def get_weather(city: str, type: str = "实时") -> str:
    #tool_name: get_weather
    """
    获取中国城市的天气
    :param city:城市名称
    :param type:类型（实时/预报）
    :return: 返回json格式天气数据
    """
    amap_key = os.getenv("AMAP_API_KEY")
    amap_url = "https://restapi.amap.com/v3/weather/weatherInfo"
    extensions = "base" if type == "实时" else "all"
    params = {
            "key": amap_key,
            "city": city,
            "extensions": extensions,
            "output": "json"
        }
    try:
        response = requests.get(amap_url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        return data
    except Exception:
        return "无法获取天气信息，请稍后重试。"

@tool
def get_current_date() -> str:
    #tool_name: get_current_date
    """
    :param: 无
    获取当前实时日期
    :return: 日期和周几
    """
    now = datetime.datetime.now()
    return f"{now.year}年{now.month}月{now.day} 周{now.weekday()if now.weekday()<6 else 7}"

#由于之后要用正则表达式匹配，这里一定要用"""而不是'''，还有一定采用专用的解释方法:return:, 还有开头解释文件名称的一定要按照格式
    