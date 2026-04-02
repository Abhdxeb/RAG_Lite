import sys
file_path = __file__.replace('\\','/')
backend_path = file_path.replace('scripts/process_document.py','')
sys.path.append(backend_path)

import os
import shutil

from scripts.vectorization import vectorization, print_vectorization_info
from scripts.vector_saving import vector_saving, print_vectorization_saving_info
from scripts.traverse_files import traverse_files
from app.config import default_vector_saving_collection

path = __file__.replace('\\', '/')
data_path =path.replace('scripts/process_document.py', 'data')
raw_data_path = data_path + '/raw_data'
processed_data_path = data_path + '/processed_data'
deleted_data_path = data_path + '/deleted_data'
failed_data_path = data_path + '/failed_data'
#print(processed_data_path + '/json_vector_storage')#test

import os

def extract_failed_files(result, output_filename_only: bool = False):
    """
    从 vector_saving (或 process_vector_saving) 的返回值中提取所有出现错误的文件地址。

    参数:
        result: vector_saving 返回的字典，包含 'saving_wrong_info' 和 'vector_data_dir' 等键。
        output_filename_only: 如果为 True，返回仅包含文件名的列表；否则返回完整路径列表（默认）。

    返回:
        去重后的失败文件列表，类型根据 output_filename_only 决定。
    """
    failed = set()

    saving_info = result.get('saving_wrong_info', {})
    wrong_messages = saving_info.get('wrong_messages', [])
    milvus_data_list = result.get('vector_data_dir', {}).get('milvus_data', [])

    if len(wrong_messages) != len(milvus_data_list):
        for md in milvus_data_list:
            for meta in md.get('metadatas', []):
                src = meta.get('source')
                if src:
                    item = os.path.basename(src) if output_filename_only else src
                    failed.add(item)
    else:
        for wmsg, md in zip(wrong_messages, milvus_data_list):
            if wmsg.get('wrong_id') != 0:
                for meta in md.get('metadatas', []):
                    src = meta.get('source')
                    if src:
                        item = os.path.basename(src) if output_filename_only else src
                        failed.add(item)

    loading_problems = result.get('vector_data_dir', {}).get('loading_problems', [])
    for prob in loading_problems:
        content = prob.get('content')
        if content and isinstance(content, str):
            if ': ' in content:
                file_path = content.split(': ', 1)[0].strip()
            else:
                file_path = content.strip()
            if '/' in file_path or '\\' in file_path or '.' in file_path:
                item = os.path.basename(file_path) if output_filename_only else file_path
                failed.add(item)

    return list(failed)

#路径检测并创建不存在的文件夹路径
def path_create(path: str):
    if os.path.exists(path):
        return
    else:
        os.makedirs(path, exist_ok=True)

#data文件初始化
def data_path_init():
    path_create(raw_data_path)
    path_create(deleted_data_path)
    path_create(failed_data_path)
    path_create(data_path)
    return

#删除Deleted_data文件夹内所有文件
def deleted_data_clear():
    deleted_file_paths = traverse_files(deleted_data_path)
    if deleted_file_paths:
        for deleted_file_path in deleted_file_paths:
            os.remove(deleted_file_path)
    else:
        return "已处理文件夹为空"
    if traverse_files(deleted_data_path):
        return "删除失败"
    return "删除成功"

#删除failed_data文件夹内所有文件
def failed_data_clear():
    failed_file_paths = traverse_files(failed_data_path)
    if failed_file_paths:
        for failed_file_path in failed_file_paths:
            os.remove(failed_file_path)
    else:
        return "处理失败文件夹为空"
    if traverse_files(failed_data_path):
        return "删除失败"
    return "删除成功"

def process_raw_data(print_infor: bool = False):

    data_dir = vectorization(
        file_paths_list=traverse_files(raw_data_path), 
        json_storage_path=processed_data_path + '/json_vector_storage',
        txt_storage_path=processed_data_path + '/txt_vector_storage'
        )

    print_vectorization_info(data_dir)
    return data_dir

#第一次理解什么是屎山，呃呃呃呃呃呃呃呃呃呃呃
def process_vector_saving(save_from_json_files: bool = False, specified_collection_name: str | None = default_vector_saving_collection, print_vector_info: bool = False, print_vector_saving_info: bool = False):
    """
    将raw_data文件夹内的文件处理之后保存到Milvus数据库中，处理后的文件会被移动到deleted_data文件夹中
    
    :param save_from_json_files: 是否从json文件夹中读取已经处理好的向量数据并保存到Milvus数据库中(这个是从默认保存的路径processed_data/json_vector_storage读取)
    :type save_from_json_files: bool
    :param specified_collection_name: 指定的Milvus集合名称，如果为None则自动生成, 如果无值则为默认值
    :type specified_collection_name: str | None
    :param print_vector_info: 是否打印向量化处理的详细信息
    :type print_vector_info: bool
    :param print_vector_saving_info: 是否打印向量保存的详细信息
    :type print_vector_saving_info: bool
    :return: dict[str, Any] - 处理结果字典，包含以下键：
        - 'saving_wrong_info': dict - Milvus 存储过程中的错误信息，包含错误ID和错误消息
        - 'vector_data_dir': dict - 向量化处理的数据目录，包含以下子键：
            - 'collection_name_list': List[str] - 生成的集合名称列表
            - 'vector_dimension_list': List[int] - 每个集合的向量维度列表
            - 'document_number_list': List[int] - 每个集合的文档数量列表
            - 'loading_problems': List[dict] - 加载文档时遇到的问题列表
            - 'milvus_data': List[dict] - Milvus 格式的数据列表，可直接用于数据库插入
    :rtype: dict[str, Any]
    """
    # print(raw_data_path)#test
    raw_data_paths_list = traverse_files(raw_data_path)
    if not raw_data_paths_list:
        return {'message': f'No data in {raw_data_path}'}
    #print('raw_data_paths_list: ', raw_data_paths_list)#test
    raw_file_name_list = traverse_files(raw_data_path, True)
    #print('raw_file_name_list: ', raw_file_name_list)#test

    if not save_from_json_files:
        data_dir = vector_saving(
            collection_name=specified_collection_name,
            doc_file_list=raw_data_paths_list, 
            json_storage_path=processed_data_path + '/json_vector_storage',
            txt_storage_path=processed_data_path + '/txt_vector_storage',
            print_vector_info=print_vector_saving_info
        )

#将错误文件移动到failed_data文件夹中
        failed_file_paths = extract_failed_files(data_dir)
        failed_file_names = extract_failed_files(data_dir, True)
        if failed_file_paths:
            for failed_file_path, failed_file_name in zip(failed_file_paths, failed_file_names):
                failed_target_path = os.path.join(failed_data_path, failed_file_name).replace('\\', '/')
                shutil.copy(failed_file_path, failed_target_path)
                os.remove(failed_file_path)

        #print('错误信息：', data_dir['saving_wrong_info'])#test

        if len(data_dir['saving_wrong_info']['wrong_messages']) == 1:
            saving_info = data_dir['saving_wrong_info']['wrong_messages'][0]
            for raw_file_path, raw_file_name in zip(raw_data_paths_list, raw_file_name_list):
                if saving_info['wrong_id'] >= 0:
                    target_path = os.path.join(deleted_data_path, raw_file_name).replace('\\', '/')
                    #print(deleted_data_path)#test
                    #print(target_path)#test
                    shutil.copy(raw_file_path, target_path)
                    os.remove(raw_file_path)
        else:            
            for raw_file_path, raw_file_name, saving_info in zip(raw_data_paths_list, raw_file_name_list, data_dir['saving_wrong_info']['wrong_messages']):
                if saving_info['wrong_id'] >= 0:
                    target_path = os.path.join(deleted_data_path, raw_file_name).replace('\\', '/')
                    #print(deleted_data_path)#test
                    #print(target_path)#test
                    shutil.copy(raw_file_path, target_path)
                    os.remove(raw_file_path)
        if print_vector_info:
            print_vectorization_saving_info(data_dir['vector_data_dir'])
    else:
        data_dir = vector_saving(
            collection_name=specified_collection_name,
            doc_file_list=raw_data_paths_list, 
            json_storage_path=processed_data_path + '/json_vector_storage',
            txt_storage_path=processed_data_path + '/txt_vector_storage',
            read_from_json_dir=True,
            print_vector_info=print_vector_saving_info
        )
        if print_vector_info:
            print_vectorization_saving_info(data_dir)
    return data_dir

data_path_init()

#process_vector_saving(specified_collection_name='my_knowledge_base')#test

#要增加处理失败之后也要放入一个文件夹内的内容, 以及增加deleted_data文件夹的自动创建（类似processed_data文件夹的自动创建）
if __name__ == "__main__":

    x = deleted_data_clear()
    print(x)