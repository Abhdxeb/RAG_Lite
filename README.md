# CampusPedia

#### 介绍
这是一款基于RAG技术的一款可以自主选取数据的agent，你可以选择你所需要分析的数据，然后经过本项目的向量化功能将其存储到milvus数据库中，之后便可非常方便地通过AI来查询、学习你上传的文件的信息。在准备好相关数据的基础上，也可以通过本项目很方便地构建一个适用于不同场景的agent。


#### 部署教程

1.  clone文件夹
2.  安装requirements的依赖项
3.  按照.en.example配置环境变量

#### 使用说明

1.  数据自动向量化处理到milvus数据库:
    将要处理的文件、文件夹放到backend/data/raw_data文件夹内，之后运行auto_vectorization.py文件，残余文件及其向量处理后的json文件分别存放到deleted_data和processed_data文件夹中，然后在app/tools/tool_pack文件夹中修改vector_query提示词（对该知识库的描述）
2.  本地启动服务器：
    运行backend/main.py，之后运行"穿透.bat"文件得到的网址即可看到信息

#### 参与贡献

1.  anonymous-master
2.  Davidipenny
3.  ZjwwZiZhu
4.  Logocceai

#测试阶段，工具配置在init_agent内，为了测试RAG性能，目前只使用一个工具