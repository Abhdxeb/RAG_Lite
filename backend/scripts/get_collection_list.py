import sys
file_path = __file__.replace('\\','/')
backend_path = file_path.replace('scripts/get_collection_list.py','')
sys.path.append(backend_path)

from typing import List
from pydantic import BaseModel, Field
from pymilvus import MilvusClient

from app.models.schemas import CollectionInfo

def get_all_collections_info() -> List[CollectionInfo]:
    """
    获取 Milvus 数据库中所有集合的名称以及它们包含的向量数量。
    
    :return: List[CollectionInfo] - 包含集合名称和向量数量的对象列表
    """
    # 初始化客户端，使用与上下文中默认相同的本地地址
    try:
        client = MilvusClient(uri="http://localhost:19530")
    except Exception as e:
        raise ValueError(f"[Error] 连接 Milvus 失败: {e}")

    collection_info_list = []
    
    try:
        # 列出所有集合的名称
        collection_names = client.list_collections()
        
        for name in collection_names:#type: ignore
            try:
                # 获取该集合的统计信息
                stats = client.get_collection_stats(collection_name=name)
                # row_count 对应集合中的实体/向量数量
                vector_num = int(stats.get('row_count', 0))
                
                # 实例化 Pydantic 模型并加入列表
                collection_info_list.append(
                    CollectionInfo(
                        collection_name=name,
                        vector_num=vector_num
                    )
                )
            except Exception as e:
                # 如果某个特定集合的信息获取失败，跳过或记为 0
                raise ValueError(f"[Warning] 无法获取集合 '{name}' 的统计信息: {e}")
                collection_info_list.append(
                    CollectionInfo(
                        collection_name=name,
                        vector_num=0
                    )
                )
                
    except Exception as e:
        raise ValueError("[Error] 获取集合列表失败: {e}")
        
    return collection_info_list

if __name__ == "__main__":
    result = get_all_collections_info()
    print(result)