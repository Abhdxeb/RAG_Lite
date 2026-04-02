import sys
file_path = __file__.replace('\\','/')
backend_path = file_path.replace('scripts/change_prompt.py','')
sys.path.append(backend_path)

import re 
import os
from typing import List, Dict, Any
from pydantic import Field

from app.models.schemas import AgentParam

def change_tool_prompt(tool_name: str, new_prompt: str | None = None) -> str :
    #new_prompt不输入就是读取，输入就是替换
    try:
        with open(backend_path + 'app/tools/tools_pack.py', "r", encoding="utf-8") as f:
            file_content = f.read()
            tool_prompt_pattern = rf'#tool_name:\s*{re.escape(tool_name)}\s*["\']{{3}}\s*(?P<prompt>[^:]+?)\s*(?=:param|\Z)'
            result = re.search(tool_prompt_pattern, file_content, re.DOTALL | re.MULTILINE).group(1).strip()#type: ignore
            if not new_prompt:
                return result
            try:
                with open(backend_path + 'app/tools/tools_pack.py', "w", encoding="utf-8") as f:
                    new_file_content = file_content.replace("    \"\"\"\n    " + result + "\n    :param", "    \"\"\"\n    " + new_prompt + "\n    :param")
                    f.write(new_file_content)
                    if not new_file_content:
                        raise Exception
                    return "成功替换"
            except Exception:
                with open(backend_path + 'app/tools/tools_pack.py', "w", encoding="utf-8") as f:
                    f.write(file_content)
                    raise ValueError("替换失败")
    except Exception:
        raise ValueError("匹配失败, 无法找到工具提示词位置")

 
def change_agent_prompt(new_prompt: str | None = None):
    try:
        with open(backend_path + 'app/core/init_agent.py', "r", encoding="utf-8") as f:
            file_content = f.read()
            agent_prompt_pattern = r'#提示词信息\s*system_prompt\s*=\s*(["\']{3}|["\'])(.*?)\1'
            result = re.search(agent_prompt_pattern, file_content, re.DOTALL | re.MULTILINE).group(2).strip()#type: ignore
            if not new_prompt:
                return result
            try:
                with open(backend_path + 'app/core/init_agent.py', "w", encoding="utf-8") as f:
                    new_file_content = file_content.replace("system_prompt=\"\"\"" + result + "\"\"\"", "system_prompt=\"\"\"" + new_prompt + "\"\"\"")
                    if not new_file_content:
                        raise Exception
                    f.write(new_file_content)
                    return "成功替换"
            except Exception:
                with open(backend_path + 'app/core/init_agent.py', "w", encoding="utf-8") as f:
                    f.write(file_content)
                    raise ValueError("替换失败")
    except Exception:
        raise ValueError("匹配失败, 无法找到工具提示词位置")

#(seed这里我设置-1为无种子，0或者None为保持不变), 两个参数都是默认值None时则直接返回temperature和seed的值的字典(其中seed是种子，相同条件下同种子可复现)
def change_agent_param(agent_param: AgentParam = AgentParam()) -> AgentParam:
    new_temperature = agent_param.temperature
    new_seed = agent_param.seed
    agent_param_pattern = r"ChatOpenAI\([\s\S]*?temperature=(?P<temperature>-?\d+(\.\d+)?|-?\.\d+|-?\d+\.|-?\d+(\.\d+)?[eE][+-]?\d+)[,|\n|\s]+seed=(?P<seed>None|\d+)[,|\n|\s]*"
    try:
        with open(backend_path + 'app/core/init_agent.py', "r", encoding="utf-8") as f:
            file_content = f.read()
            result  = re.search(agent_param_pattern, file_content, re.DOTALL | re.MULTILINE)
            if result:
                old_temperature = float(result.group('temperature'))
                temp = result.group('seed')
                if temp == 'None':
                    old_seed = None
                else:
                    old_seed = int(temp)
            if not new_seed and not new_temperature:
                return AgentParam(temperature=old_temperature, seed=old_seed)
            try:
                with open(backend_path + 'app/core/init_agent.py', "w", encoding="utf-8") as f:
                    final_seed = old_seed
                    final_temperature = old_temperature
                    if new_temperature:
                        new_file_content = file_content.replace("temperature=" + str(old_temperature) + ",", "temperature=" + str(new_temperature) + ",")
                        final_temperature = new_temperature
                    else:
                        new_file_content = file_content
                    if new_seed:
                        if new_seed == -1:
                            new_new_file_content = new_file_content.replace("seed=" + str(old_seed) + ",", "seed=None,")
                        else:
                            new_new_file_content = new_file_content.replace("seed=" + str(old_seed) + ",", "seed=" + str(new_seed) + ",")
                        final_seed = new_seed
                    f.write(new_new_file_content)
                    return AgentParam(temperature=final_temperature, seed=final_seed)
            except Exception:
                with open(backend_path + 'app/core/init_agent.py', "w", encoding="utf-8") as f:
                    f.write(file_content)
                raise ValueError("替换失败")
    except Exception:
        raise ValueError("匹配失败, 无法找到参数位置")

#为默认值None时输出目前集合名称
def change_vector_query_collection(new_collection: str | None = None):
    config_path = backend_path + 'app/config.py'
    collection_config_pattern = r'vectory_query_collections\s*=\s*\[\s*["\'](?P<collection>[^"\']+)["\']\s*]'
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            file_content = f.read()
            result = re.search(collection_config_pattern, file_content, re.DOTALL | re.MULTILINE)
            print(file_content)
            if result:
                old_collection = result.group('collection')
            else:
                raise ValueError("无法定位collection配置的位置")
            if not new_collection:
                return old_collection
            try:
                with open(config_path, "w", encoding="utf-8") as f:
                    new_file_content = file_content.replace("vectory_query_collections = [\"" + old_collection + "\"]", "vectory_query_collections = [\"" + new_collection + "\"]")
                    if not new_file_content:
                        raise Exception
                    f.write(new_file_content)
                    return "成功替换"
            except Exception:
                with open(config_path, "w", encoding="utf-8") as f:
                    f.write(file_content)
                    raise ValueError("替换失败")
    except Exception:
        raise ValueError("匹配失败, 无法找到工具提示词位置")
        
        


'''       
if __name__ == "__main__":
    result = change_tool_prompt("bocha_search", """
从博查搜索网页信息和网页链接
    :query:要搜索的内容
    :summary:是否要摘要:1为是,0为否
    :count:返回的结果条数,根据问题选择
    :return: 返回json格式搜索结果123
    """)
    print(result)
'''
'''
if __name__ == "__main__":
    result = change_agent_prompt("你是一个查询小助手，回复时简略一些.")
    print(result)
'''

if __name__ == "__main__":
    result = change_vector_query_collection()
    print(result)
