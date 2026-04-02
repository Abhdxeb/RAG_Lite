import re
import pandas as pd
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_community.document_loaders import PyMuPDFLoader, Docx2txtLoader, TextLoader, UnstructuredFileLoader
import os
import json
import uuid
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI
from typing import List, Dict, Any
from langchain.embeddings.base import Embeddings
from langchain_community.document_loaders import PyMuPDFLoader, Docx2txtLoader, TextLoader, CSVLoader, JSONLoader, UnstructuredMarkdownLoader, UnstructuredHTMLLoader, UnstructuredXMLLoader, UnstructuredExcelLoader, UnstructuredPowerPointLoader, UnstructuredEPubLoader, UnstructuredImageLoader, PythonLoader, TomlLoader, UnstructuredODTLoader


load_dotenv()
QWEN_API_KEY = os.getenv("QWEN_API_KEY")
QWEN_BASE_URL = os.getenv("QWEN_BASE_URL")

client = OpenAI(
    api_key=QWEN_API_KEY,
    base_url=QWEN_BASE_URL,
    timeout=30,
    max_retries=3
)

def file_loader(file_path: str):
    # 跳过 Office 临时文件
    if os.path.basename(file_path).startswith('~$'):
        return {'wrong_info': 2, 'content': file_path}

    file_ext = os.path.splitext(file_path)[1].lower()
    try:
        docs = []
        loader = None

        if file_ext == ".pdf":
            loader = PyMuPDFLoader(file_path)
        elif file_ext == ".docx":
            loader = Docx2txtLoader(file_path)
        elif file_ext in [".txt", ".text"]:
            loader = TextLoader(file_path, encoding='utf-8', autodetect_encoding=True)
        elif file_ext == ".csv":
            loader = CSVLoader(file_path, encoding="utf-8")
        elif file_ext == ".json":
            loader = JSONLoader(file_path, jq_schema='.', text_content=False)
        elif file_ext == ".md":
            loader = UnstructuredMarkdownLoader(file_path)
        elif file_ext in [".html", ".htm"]:
            loader = UnstructuredHTMLLoader(file_path)
        elif file_ext == ".xml":
            loader = UnstructuredXMLLoader(file_path)
        elif file_ext in [".xlsx", ".xls"]:
            loader = UnstructuredExcelLoader(file_path)
        elif file_ext in [".pptx", ".ppt"]:
            loader = UnstructuredPowerPointLoader(file_path)
        elif file_ext == ".epub":
            loader = UnstructuredEPubLoader(file_path)
        elif file_ext == ".py":
            loader = PythonLoader(file_path)
        elif file_ext == ".toml":
            loader = TomlLoader(file_path)
        elif file_ext == ".odt":
            loader = UnstructuredODTLoader(file_path)

        # --- 不支持的格式 ---
        else:
            return {'wrong_info': 1, 'content': file_path}

        # 执行加载
        docs = loader.load()
        return {'wrong_info': 0, 'content': docs}

    except Exception as e:
        return {'wrong_info': 3, 'content': f"{file_path}: {str(e)}"}



# 文档分割
def text_splitting(docs, chunk_size: int = 1000, chunk_overlap: int = 200):
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
    )
    all_spits = text_splitter.split_documents(docs)
    return all_spits

# 嵌入向量
def get_embedding(text: str):
    cleaned_text = text.strip()
    response = client.embeddings.create(
        input=cleaned_text,
        model="text-embedding-v3"
    )
    return response.data[0].embedding

# 自定义Embeddings，通义千问好像不支持langchain方法
class CustomOpenAIEmbeddings(Embeddings):
    def __init__(self, model: str = "text-embedding-v3"):
        self.model = model

#嵌入,batch_size是最大处理长度
    def embed_documents(self, texts: List[str], batch_size: int = 10) -> List[List[float]]:
        cleaned_texts = [text.strip() for text in texts]
        all_embeddings = []
        for i in range(0, len(cleaned_texts), batch_size):
            batch_texts = cleaned_texts[i : i + batch_size]
            response = client.embeddings.create(
                input=batch_texts,
                model=self.model
            )
            batch_embeddings = [item.embedding for item in response.data]
            all_embeddings.extend(batch_embeddings)
        return all_embeddings

    def embed_query(self, text: str) -> List[float]:
        return get_embedding(text)

#默认保存到json_vector_storage文件夹中
class MilvusVectorStorage:
    def __init__(self, json_storage_dir: str = "./json_vector_storage"):
        self.storage_dir = json_storage_dir
        os.makedirs(json_storage_dir, exist_ok=True)

#保存json文件
    def save_documents(self, documents: List[Document], embeddings_list: List[List[float]], file_name: str, collection_name: str | None = None, json_storage: bool = False):
        if not collection_name:
            base_name = os.path.splitext(os.path.basename(file_name))[0]
            collection_name = f"collection_{base_name}"
        storage_data = {
            "collection_name": collection_name,
            "file_name": file_name,
            "timestamp": datetime.now().isoformat(),
            "documents": [],
            "metadata_schema": {
                "source": "str",
                "page": "int",
                "start_index": "int",
                "chunk_id": "int"
            },
            "vector_dimension": len(embeddings_list[0]) if embeddings_list else 0,
            "total_chunks": len(documents)
        }
        for i, (doc, embedding) in enumerate(zip(documents, embeddings_list)):
            doc_id = str(uuid.uuid4())
            doc_data = {
                "id": doc_id,
                "vector": embedding,
                "text": doc.page_content,
                "metadata": {
                    "source": doc.metadata.get("source", file_name),
                    "page": doc.metadata.get("page", 0),
                    "start_index": doc.metadata.get("start_index", 0),
                    "chunk_id": i
                }
            }
            storage_data["documents"].append(doc_data)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        json_filename = f"{collection_name}_{timestamp}.json"
        json_path = os.path.join(self.storage_dir, json_filename)
        with open(json_path, 'w', encoding='utf-8') as f:
            json_data = storage_data.copy()
            json_data["documents"] = [
                {**doc, "vector": [float(x) for x in doc["vector"]]}
                for doc in json_data["documents"]
            ]
            json.dump(json_data, f, ensure_ascii=False, indent=2)
        return json_path, collection_name, storage_data['vector_dimension'], storage_data['total_chunks'] #后面两个参数分别代表向量维度和文档数量

#加载文件
    def load_documents_from_file(self, file_path: str) -> Dict[str, Any]:
        if file_path.endswith('.json'):
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            raise ValueError("只支持.json 文件")

#转化为milvus集合格式
    def export_for_milvus(self, file_path: str) -> Dict[str, Any]:
        data = self.load_documents_from_file(file_path)
        milvus_data = {
            "collection_name": data["collection_name"],
            "vectors": [doc["vector"] for doc in data["documents"]],
            "ids": [doc["id"] for doc in data["documents"]],
            "metadatas": [doc["metadata"] for doc in data["documents"]],
            "documents": [doc["text"] for doc in data["documents"]]
        }
        return milvus_data

def save_milvus_format_text(
        json_file_path: str, 
        local_storage: MilvusVectorStorage, 
        file_name: str, 
        txt_storage: bool = False,
        txt_storage_path: str = "./txt_vector_storage", 
        collection_name: str | None= None):
    '''
    读取json文件转化为milvus格式, 可以选择保存到.txt文件，中默认保存到txt_vector_storage文件夹中

    :param json_file_path: json文件路径
    :param local_storage: MilvusVectorStorage对象
    :param file_name: 原始文件名
    :param txt_storage: 是否保存txt文件
    :param txt_storage_path: txt文件存放文件夹地址（自动创建）
    :param collection_name: 集合名称
    :return:
        dict[str, Any]: Milvus格式的字典，包含:
            -"collection_name": 集合名称
            -"vectors": List[list[float]]: 集合向量
            -"ids": List[str]: 文档ID, 对应Milvus的ID字段
            -"metadatas": List[str]: 元数据
            -"documents": List[str]: 文本内容, 对应Milvus的text字段
    '''
    os.makedirs(txt_storage_path, exist_ok=True)
    if not collection_name:
        base_name = os.path.splitext(os.path.basename(file_name))[0]
        collection_name = f"collection_{base_name}"
    milvus_data = local_storage.export_for_milvus(json_file_path)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    txt_filename = f"{collection_name}_{timestamp}.txt"
    txt_path = os.path.join(txt_storage_path, txt_filename)
    if txt_storage:
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(str(milvus_data))
    return milvus_data

def vectorization(
        file_paths_list: List[str],
        chunk_size: int = 1000, 
        chunk_overlap: int = 200,
        txt_storage: bool = False,
        json_storage_path: str = "./json_vector_storage", 
        txt_storage_path: str = "./txt_vector_storage",
        collection_name: str | None = None, 
        batch_size: int = 10):
    """
    对文件进行批量向量化处理，并保存到json和txt文件夹目录中, 目前只支持word,pdf,txt形式，你们想要别的什么常用的文件格式也可以加

    :param file_paths_list: 需处理的文件地址的列表（必填）
    :param chunk_size: 文本分片大小
    :param chunk_overlap: 片段重叠长度（这两个是文本分割的时候用到的，你们不用管
    :param txt_strorage: 是否保存txt文件
    :param json_storage_path: json文件存放文件夹地址（自动创建）
    :param txt_storage_path: txt文件存放文件夹地址（自动创建）
    :param collection_name: 设定集合名称
    :param batch_size: 批次大小,Qwen的文本分割模型好像最大是16，根据实际情况调整
    :return:
        dict[str, list[Any]]: 处理结果字典信息, 包含:
            -'collection_name_list': List[str] 集合名称列表
            -'vector_dimension_list': List[int] 集合向量维度列表
            -'document_number_list': List[int] 集合文档数量列表
            -'loading_problems': List[dict] 集合处理问题列表，每个元素包含:
                --'wrong_info': int 错误信息
                --'content': 错误文档名称（其他错误的话还会包含错误内容）
            -'milvus_data': List[dict] Milvus格式的字典，方便快速存储到milvus数据库,每个元素包含:
                --"collection_name": 集合名称
                --"vectors": List[list[float]]: 集合向量
                --"ids": List[str]: 文档ID, 对应Milvus的ID字段
                --"metadatas": List[str]: 元数据
                --"documents": List[str]: 文本内容, 对应Milvus的text字段
    """
    embeddings = CustomOpenAIEmbeddings(model="text-embedding-v3")
    local_storage = MilvusVectorStorage(json_storage_path)
    data_dir = {'collection_name_list': [], 'vector_dimension_list': [], 'document_number_list': [], 'loading_problems': [], 'milvus_data':[]}
    used_collection_names = set()
    for file_path in file_paths_list:
        file_collection_name = None
        if collection_name:
            base_name = collection_name
            counter = 1
            file_collection_name = base_name
            while file_collection_name in used_collection_names:
                file_collection_name = f"{base_name}_{counter}"
                counter += 1
        else:
            # 1. 获取原始文件名 (例如: "d89dbc50-8e0a...")
            raw_name = os.path.splitext(os.path.basename(file_path))[0]
            # 2. 【核心修改】使用正则清洗：把所有“不是字母、数字、下划线”的字符都替换成 "_"
            # 这样 "a-b-c" 就会变成 "a_b_c"
            safe_name = re.sub(r'[^a-zA-Z0-9_]', '_', raw_name)
            # 3. 拼接前缀 (Milvus 要求必须以字母或下划线开头)
            file_collection_name = f"collection_{safe_name}"
            # 4. 处理重名逻辑 (保持不变)
            counter = 1
            original_name = file_collection_name
            while file_collection_name in used_collection_names:
                file_collection_name = f"{original_name}_{counter}"
                counter += 1
        used_collection_names.add(file_collection_name)
        file_loader_info = file_loader(file_path)
        wrong_info = file_loader_info["wrong_info"]
        if not wrong_info:
            docs = file_loader_info['content']
            splits = text_splitting(docs, chunk_size, chunk_overlap)
            texts = [doc.page_content for doc in splits]
            doc_embeddings = embeddings.embed_documents(texts, batch_size)
            json_path, final_collection_name, vector_dimension, document_number = local_storage.save_documents(splits,doc_embeddings,file_path,file_collection_name)
            data_dir['milvus_data'].append(save_milvus_format_text(json_path, local_storage, file_path, txt_storage, txt_storage_path, final_collection_name))
            data_dir['collection_name_list'].append(final_collection_name)
            data_dir['vector_dimension_list'].append(vector_dimension)
            data_dir['document_number_list'].append(document_number)
        else:
            data_dir['loading_problems'].append(file_loader_info)
    return data_dir

#输出信息
def print_vectorization_info(data_dir: Dict[str, Any]):
    """
    输出vectorization的信息
    :param data_dir: 与vectorization的返回值数据类型一致
    :return: 无
    """
    length = len(data_dir['collection_name_list'])
    wrong_count = len(data_dir['loading_problems'])
    if length:
        dimension_number_judge = data_dir['vector_dimension_list'][0]
        for i in range(0, length):
            vector_dimension = data_dir['vector_dimension_list'][i]
            print(f'集合名称：{data_dir['collection_name_list'][i]},',end='')
            print(f'向量维度： {vector_dimension},',end='')
            print('文档数量：', data_dir['document_number_list'][i])
            if vector_dimension != dimension_number_judge:
                dimension_number_judge = -1
    else:
        print('无集合')
        dimension_number_judge = -2

    if dimension_number_judge == -1:
        print('有向量维度不同')
    elif dimension_number_judge == -2:
        pass
    else:
        print('所有向量维度均为', dimension_number_judge)   # + f'wrong message: {wrong_info}'
    if wrong_count:
        print('无法加载的文件：')
        for i in range(0, wrong_count):
            loading_problem = data_dir['loading_problems'][i]
            wrong_info = loading_problem['wrong_info']
            print(data_dir['loading_problems'][i]['content'],'，错误信息：',end='')
            if wrong_info == 1:
                print('无法识别的文件格式')
            elif wrong_info == 2:
                print('office临时文件')
            elif wrong_info == 3:
                print('其他错误')
    else:
        print('文件全部加载成功!')
