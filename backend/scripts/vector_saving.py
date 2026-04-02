import sys
current_path = __file__.replace('\\', '/')
backend_path = current_path.replace('scripts/vector_saving.py', '')
sys.path.append(backend_path)

import os
from pymilvus import MilvusClient, DataType
from typing import Dict, List, Any
import json

from scripts.vectorization import vectorization, print_vectorization_info
from scripts.read_json_vector import read_json_vector_files
from app.config import milvus_url

def insert_to_milvus(processed_data: Dict[str, Any], spicified_collection_name: str | None = None, milvus_url: str = milvus_url, read_from_json_dir: bool = False) -> Dict[str, Any]:
    # 初始化客户端
    results = []
    try:
        client = MilvusClient(uri=milvus_url)
    except Exception as e:
        return {
        'wrong_id': -5,
        'wrong_messages': [{'wrong_id': -1, 'wrong_message': str(e)}]
    }

    milvus_data_list = processed_data.get('milvus_data', [])
    
    #print('客户端初始化后', milvus_data_list)#test

    if not milvus_data_list:
        return {
        'wrong_id': -5,
        'wrong_messages': [{'wrong_id': -2, 'wrong_message': 'No data found'}]
    }
    
    for file_data in milvus_data_list:
        if not spicified_collection_name:
            collection_name = file_data["collection_name"]
        else:
            collection_name = spicified_collection_name
        vectors = file_data["vectors"]
        ids = file_data["ids"]
        metadatas = file_data["metadatas"]
        texts = file_data["documents"]
        
        if not vectors: 
            results.append({'wrong_id': -4, 'wrong_message': f'Empty vectors for collection {collection_name}'})
            continue
            
        dim = len(vectors[0])
        total_rows = len(vectors)

        # 检查并创建集合
        if not client.has_collection(collection_name):
            schema = client.create_schema(auto_id=False, enable_dynamic_field=True)
            schema.add_field(field_name="id", datatype=DataType.VARCHAR, max_length=64, is_primary=True)
            schema.add_field(field_name="vector", datatype=DataType.FLOAT_VECTOR, dim=dim)
            schema.add_field(field_name="text", datatype=DataType.VARCHAR, max_length=65535)
            schema.add_field(field_name="metadata", datatype=DataType.JSON)

            index_params = client.prepare_index_params()
            index_params.add_index(field_name="vector", index_type="AUTOINDEX", metric_type="COSINE")
            
            client.create_collection(
                collection_name=collection_name,
                schema=schema,
                index_params=index_params
            )

        # 组装数据
        rows = []
        for i in range(total_rows):
            rows.append({
                "id": ids[i],
                "vector": vectors[i],
                "text": texts[i],
                "metadata": metadatas[i]
            })

        try:
            res = client.insert(collection_name=collection_name, data=rows)
            results.append({'wrong_id': 0, 'wrong_message': {'insert_count': res['insert_count'], 'collection_name': collection_name}})
        except Exception as e:
            results.append({'wrong_id': -3, 'wrong_message': str(e), 'collection_name': collection_name})
    
    return {
        'wrong_id': 0 if all(r['wrong_id'] == 0 for r in results) else -5,
        'wrong_messages': results
    }

def vector_saving(doc_file_list: List[str], milvus_url: str = "http://localhost:19530", 
                chunk_size: int = 500, chunk_overlap: int = 50,
                json_storage_path: str | None = None, txt_storage_path: str = "./txt_vector_storage", 
                collection_name: str | None = None, batch_size: int = 10, 
                read_from_json_dir: bool = False, print_vector_info: bool = False):
    """
    向量存储的主要处理函数，支持两种工作模式：
    1. 从原始文档处理并存储到 Milvus（默认模式）
    2. 从已处理的 JSON 文件直接读取并存储到 Milvus
    
    :param doc_file_list: 需要处理的文档列表
    :type doc_file_list: List[str]
    :param milvus_url: Milvus 数据库的连接 URL，默认为 "http://localhost:19530"
    :type milvus_url: str
    :param chunk_size: 文本分块大小，用于文档分割，默认为 500
    :type chunk_size: int
    :param chunk_overlap: 文本块之间的重叠大小，用于文档分割，默认为 50
    :type chunk_overlap: int
    :param json_storage_path: JSON 格式向量数据的存储路径，默认为 "./json_vector_storage", 当read_from_json_dir=True时，此路径代表读取的json文件的目录
    :type json_storage_path: str | None
    :param txt_storage_path: TXT 格式向量数据的存储路径，默认为 "./txt_vector_storage"
    :type txt_storage_path: str
    :param collection_name: 指定 Milvus 集合名称。如果为 None，则自动生成集合名称
    :type collection_name: str | None
    :param batch_size: 嵌入向量处理的批次大小，影响 API 调用效率，默认为 10
    :type batch_size: int
    :param read_from_json_dir: 工作模式选择标志。如果为 True，则直接从 JSON 目录读取已处理的向量数据；如果为 False，则从原始文档开始处理，此时该参数为必填参数
    :type read_from_json_dir: bool
    :param print_vector_info: 是否在控制台打印向量化处理的详细信息，默认为 False
    :type print_vector_info: bool
    
    :return: dict[str, Any] - 处理结果字典，包含以下键：
        - 'saving_wrong_info': dict - Milvus 存储过程中的错误信息，包含错误ID和错误消息
        - 'vector_data_dir': dict - 向量化处理的数据目录，包含以下子键：
            - 'collection_name_list': List[str] - 生成的集合名称列表
            - 'vector_dimension_list': List[int] - 每个集合的向量维度列表
            - 'document_number_list': List[int] - 每个集合的文档数量列表
            - 'loading_problems': List[dict] - 加载文档时遇到的问题列表
            - 'milvus_data': List[dict] - Milvus 格式的数据列表，可直接用于数据库插入
    
    工作流程：
    1. 验证输入：检查所有文档目录是否存在
    2. 模式选择：
        a) 当 read_from_json_dir=True 时：
           - 直接从指定的 JSON 目录读取已处理的向量数据
           - 跳过文档加载、文本分割和向量化过程
        b) 当 read_from_json_dir=False 时（默认）：
           - 执行完整的向量化处理流程：
             * 加载原始文档（支持 PDF、DOCX、TXT 格式）
             * 对文本进行分块处理
             * 生成嵌入向量
             * 保存为 JSON 和 TXT 格式（可选）
    3. 数据库操作：
        - 连接 Milvus 数据库
        - 创建集合（如果不存在）
        - 将向量数据插入到对应的集合中
    
    错误处理：
    - 文档目录不存在：返回错误信息，不继续处理
    - 数据库连接失败：返回连接错误信息
    - 数据插入失败：返回具体的插入错误信息
    - 空向量数据：跳过该集合的插入操作
    
    使用示例：
    1. 从原始文档处理：
        result = vector_saving(
            doc_dir_list=["docs/papers", "docs/reports"],
            milvus_url="http://localhost:19530",
            chunk_size=1000,
            collection_name="my_documents"
        )
    
    2. 从 JSON 文件直接读取：
        result = vector_saving(
            doc_dir_list=["./json_vector_storage"],
            read_from_json_dir=True,
            milvus_url="http://localhost:19530"
        )
    
    注意事项：
    - 确保 Milvus 服务已启动且可访问
    - 确保 OpenAI API 密钥已正确配置（当处理原始文档时）
    - 集合名称需符合 Milvus 命名规范（字母、数字、下划线）
    - 批量处理大量文档时，注意 API 调用限制和内存使用
    """
    for doc_dir in doc_file_list:
        if not os.path.exists(doc_dir):
            data_dir = {
                'saving_wrong_info': {'wrong_id': -5, 'wrong_message': f'File does not exist: {doc_dir}'},
                'vector_data_dir': {}
            }
    if read_from_json_dir:
        if not json_storage_path:
            raise ValueError("json_storage_path must be provided when read_from_json_dir is True")
        milvus_data_list = read_json_vector_files(json_storage_path)
        # 转换为 vectorization 相似的格式
        processed_data = {
            'milvus_data': [item['milvus_data'] for item in milvus_data_list]
        }
        wrong_info = insert_to_milvus(processed_data, collection_name, milvus_url)
        data_dir = {
            'saving_wrong_info': wrong_info,
            'vector_data_dir': processed_data
        }
    else:
        if not json_storage_path:
            json_storage_path = "./json_vector_storage"
        data_dir = {'saving_wrong_info': [], 'vector_data_dir': {}}
        result = vectorization(
            file_paths_list=doc_file_list,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            batch_size=batch_size,
            json_storage_path=json_storage_path,
            txt_storage_path=txt_storage_path,
        )
        #print('向量化结果', data_dir)#test

        data_dir['vector_data_dir'] = result
        #print('向量化数据目录', result) #test
        wrong_info = insert_to_milvus(result, collection_name, milvus_url)

        data_dir['saving_wrong_info'] = wrong_info
    return data_dir

def print_vectorization_saving_info(data_dir):
    wrong_info = data_dir['saving_wrong_info']
    wrong_id = wrong_info['wrong_id']
    
    if wrong_id == -1:
        print(f"连接 Milvus 失败，请检查 Docker 是否启动且端口 19530 是否开放。\n错误信息: {wrong_info['wrong_message']}")
    elif wrong_id == -2:
        print("没有数据需要导入。")
    elif wrong_id == -3:
        print(f"插入失败: {wrong_info['wrong_message']}")
    elif wrong_id == -4:
        print("所有数据条目均为空向量，未执行插入操作。")
    elif wrong_id == -5:
        print(f"目录不存在: {wrong_info['wrong_message']}")
    elif wrong_id == 0:
        if isinstance(wrong_info['wrong_message'], list):
            for result in wrong_info['wrong_message']:
                if result['wrong_id'] == 0:
                    print(f"成功插入 {result['wrong_message']['insert_count']} 条数据到 {result['wrong_message']['collection_name']}")
                else:
                    print(f"插入失败: {result['wrong_message']}")
        else:
            print(f"成功插入 {wrong_info['wrong_message']['insert_count']} 条数据到 {wrong_info['wrong_message']['collection_name']}")
    else:
        print(f"未知错误: {wrong_info}")
