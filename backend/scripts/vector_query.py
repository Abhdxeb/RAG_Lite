import sys
import os
from typing import List, Dict, Any, Union
from dotenv import load_dotenv
from pymilvus import MilvusClient

current_dir = os.path.dirname(os.path.abspath(__file__))
backend_path = os.path.dirname(current_dir)
sys.path.append(backend_path)


from scripts.vectorization import get_embedding
from app.config import milvus_url

load_dotenv()

# --- 2. 全局配置 ---
MILVUS_URL = milvus_url

def search_files(
    messages: str, 
    collection_names: list,
    top_k: int = 3, 
) -> Dict[str, Any]:
    """
    在 Milvus 中搜索与 messages 最相似的文本片段。

    :param messages: 用户查询内容 (str)
    :param collection_names: 指定搜索的集合列表 (list)
    :param top_k: 返回结果数量 (int)
    :return: 字典结构
        - 'wrong_id': int (0: 成功, -1: 连接失败, -2: 向量化失败, -3: 集合不存在/搜索失败)
        - 'wrong_info': str | None (错误信息)
        - 'results': List[Dict] | None (搜索结果列表)
    """
    
    # 1. 初始化客户端
    try:
        client = MilvusClient(uri=MILVUS_URL)
    except Exception as e:
        return {
            'wrong_id': -1, 
            'wrong_info': f"连接 Milvus 失败: {str(e)}", 
            'results': None
        }

    # 2. 确定目标集合
    target_collections = []
    target_collections = collection_names

    # 简单检查集合是否存在 (只要有一个不存在就记录警告，但继续尝试其他的)
    valid_collections = []
    for name in target_collections:
        if client.has_collection(name):
            valid_collections.append(name)
    
    if not valid_collections:
        return {
            'wrong_id': -3,
            'wrong_info': f"目标集合不存在或未找到: {target_collections}",
            'results': []
        }

    # 3. 向量化用户输入
    try:
        query_vector = get_embedding(messages)
    except Exception as e:
        return {
            'wrong_id': -2,
            'wrong_info': f"向量化失败: {str(e)}",
            'results': None
        }

    # 4. 执行搜索
    all_results = []
    
    for col_name in valid_collections:
        try:
            res = client.search(
                collection_name=col_name,
                data=[query_vector],
                limit=top_k,
                output_fields=["text", "metadata"], 
                search_params={"metric_type": "COSINE", "params": {}} 
            )

            # 解析结果
            for hits in res:
                for hit in hits:
                    entity = hit['entity']
                    metadata = entity.get('metadata', {})
                    all_results.append({
                        "score": hit['distance'],
                        "content": entity.get('text', ''),
                        "source": metadata.get('source', '未知来源'),
                        "metadata": metadata
                    })
        except Exception as e:
            # 单个集合搜索失败不中断整体流程，但记录错误供调试
            print(f"[Warning] 搜索集合 {col_name} 失败: {e}")
            continue

    # 5. 排序与截断 (因为可能搜索了多个集合，需要统一排序)
    # 按相似度(score)从高到低排序
    sorted_results = sorted(all_results, key=lambda x: x['score'], reverse=True)
    
    # 取前 top_k 个
    final_results = sorted_results[:top_k]

    return {
        'wrong_id': 0,
        'wrong_info': None,
        'results': final_results
    }
