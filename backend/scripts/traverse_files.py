import os
def traverse_files(file_dir: str, get_file_name_list: bool = False):
    """
    遍历文件目录下的所有文件
    :param file_dir: 文件目录地址
    :param get_file_name_list: 若为true则改为返回文件名字符串列表
    :return: List[str]
        文件目录下的所有文件的文件地址字符串或者文件名字符串组成的列表
    """
    file_path_list = []
    file_name_list = []
    for root, dirs, files in os.walk(file_dir):
        for file_path in files:
            if get_file_name_list:
                file_name_list.append(file_path)
            else:
                full_path = os.path.join(root, file_path).replace('\\', '/')
                file_path_list.append(full_path)
    if get_file_name_list:
        return file_name_list
    return file_path_list