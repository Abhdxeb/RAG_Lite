import sys
current_path = __file__.replace('\\', '/')
backend_path = current_path.replace('/scripts/upload_milvus_test.py', '')
sys.path.append(backend_path)

from scripts.vector_saving import vector_saving, print_vectorization_saving_info
from scripts.traverse_files import traverse_files

if __name__ == "__main__":
    # 测试插入数据到 Milvus, 测试数据路径在test_data文件夹中
    file_path_dir = backend_path.replace('/backend', '') + '/test_data'
    data_dir = vector_saving(doc_file_list=traverse_files(file_path_dir), collection_name='test10086', print_vector_info=True)
    print_vectorization_saving_info(data_dir)
    print('Finished uploading vectors to Milvus.')

