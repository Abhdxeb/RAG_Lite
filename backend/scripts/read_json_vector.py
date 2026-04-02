import sys
file_path = __file__.replace('\\','/')
backend_path = file_path.replace('scripts/test.py','')
sys.path.append(backend_path)

from typing import Dict, List, Any

from scripts.vectorization import save_milvus_format_text, MilvusVectorStorage
from scripts.traverse_files import traverse_files

def read_json_vector_files(json_dir: str = backend_path + 'data/processed_data/json_vector_storage')-> List[Dict[str, Any]]:
    '''
    直接读取处理过的json文件并转化为milvus格式的数据字典列表
    
    :param json_dir: str 读取的json文件目录
    :return: List[Dict[str, Any]] milvus格式信息的字典列表
        -'file_name': str JSON文件名
        -'milvus_data': List[dict] Milvus格式的字典，方便快速存储到milvus数据库,每个元素包含:
            --"collection_name": 集合名称
            --"vectors": List[list[float]]: 集合向量
            --"ids": List[str]: 文档ID, 对应Milvus的ID字段
            --"metadatas": List[str]: 元数据
            --"documents": List[str]: 文本内容, 对应Milvus的text字段
    '''
    json_files_list = traverse_files(json_dir)
    local_storage = MilvusVectorStorage(json_dir)

    milvus_data_list = []

    for json_file in json_files_list:
        file_name=json_file.split('/')[-1]
        milvus_data_list.append({'file_name': file_name, 'milvus_data': save_milvus_format_text(json_file_path=json_file, local_storage=local_storage, file_name=file_name)})
    return milvus_data_list

