import hashlib
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
import os
import json
from loader import *
from git import Repo
import re

def load_config():
  with open(os.environ["config_file"], 'r') as file:
      data = json.load(file)
  return data

config=load_config()

persist_directory = config["vdb_path"]
init=False
if not os.path.exists(persist_directory+"/chroma.sqlite3"):
    init=True

embeddings = HuggingFaceEmbeddings(model_name=config["embedding_model"])

vectordb = Chroma(
        embedding_function=embeddings,
        persist_directory=persist_directory
    )




def cleaning_docs(splitted_doc):
    lst_splitted_doc=[]
    ids=[]
    for doc in splitted_doc:
        if not doc:
            print("Doc is empty. Doc: "+str(doc))
        elif not doc.metadata:
            print("Doc metadata is empty. Doc: "+str(doc)+" / metadata: "+str(doc.metadata))
        else:
            if len(doc.metadata)>0:
                sha = hashlib.sha256()
                sha.update(str(doc.metadata).encode())
                id=sha.hexdigest()
                doc.page_content=doc.page_content.replace("\nCopy","\nCode:\n")
                if id not in ids:
                    ids.append(str(id))
                    lst_splitted_doc.append(doc)
                    print("Generating id: "+str(id)+" / metadata: "+str(doc.metadata))
                    #logger.info("doc: "+str(doc))

    return (ids,lst_splitted_doc)

def add_vector_databases(splitted_docs):
    for key,content in splitted_docs.items():
        add_vector_database(key,content)

def add_vector_database(key,splitted_doc):
    (ids,splitted_doc)=cleaning_docs(splitted_doc)
    print("Adding: "+key+" to Chroma Vector Database")
    if len(splitted_doc) > 0:
        vectordb.add_documents(documents=splitted_doc, ids=ids)
        print("Adding: "+key+" to Chroma Vector Database - Done. Hash: "+ str(ids))
    else:
        print("Adding: "+key+" to Chroma Vector Database - ERROR(doc is empty). Hash: "+ str(ids))
    return ids


def save_vdb():
    nso_vers=config["doc_vers"]
    markdown_path = config["markdown_path"]
    repo = Repo(markdown_path)
    for ver in nso_vers:
        logger.info("Loading NSO "+str(ver)+" documentation")
        if ver!="latest":
            logger.info("Checking out NSO version: "+str(ver))
            repo.git.checkout(ver)
        else:
            logger.info("Checking out NSO version: "+str(ver))
            repo.git.checkout("main")
        repo.git.pull()
        
        path=find_markdown_files(markdown_path,nso_ver=ver)
        print(path)
        contents={}
        for url,markdown_path_file in path.items():
            print(f"Processing markdown file: {markdown_path_file}")
            markdown_document=article_loader(markdown_path_file)
            splitter=markdown_splitter(markdown_document,url,markdown_path_file,ver)
            #print(splitter)
            contents[url]=splitter
            print(f"Total document chunks: {len(splitter)}")
        add_vector_databases(contents)


def query_vdb(query,mode="similarity",top_result=2,filter={}):
    logger.info("Querying Vector DB in "+ mode+": "+ query)
    datas={}
    out=""
    nso_ver = re.search('6.[1-9]', query)
    if nso_ver:
        nso_ver=nso_ver.group(0)
        logger.info("NSO Version extracted from query: "+ str(nso_ver))
        filter_data=[{"NSO Version": nso_ver}]
        if len(filter)>0:
            filter_data.append(filter)
            intro={"$and": filter_data}
        else:
            intro={"NSO Version": nso_ver}
        filter=intro
        logger.info("Filter update to query: "+ str(filter))
        nso_ver_full = re.search('6.[1-9][.1-9]*', query).group(0)
        query=query.replace(nso_ver_full,"")
        logger.info("Query update to: "+ str(query))

    if mode == "similarity":
        logger.info("similarity_search")
        if len(filter)>0:
            results = vectordb.similarity_search(
            query,
            k=top_result,
            filter=filter
            )
        else:
            results = vectordb.similarity_search(
            query,
            k=top_result
            )

    else:
        logger.info("max_marginal_relevance_search")
        if len(filter)>0:
            results=vectordb.max_marginal_relevance_search(query,k=top_result, filter=filter)
        else:
            results=vectordb.max_marginal_relevance_search(query,k=top_result)
    #print(str(results))
    for res in results:
        logger.info("Result obtained from vdb: "+str(res))
        index=""
        for key,title in res.metadata.items():
            index=index+title+"-"
        index=index[:-1]
        #print(index)
        title_str="title: "
        url_str="url: "
        for title,data in res.metadata.items():
            if "Header" in title:
                title_str=title_str+data+" - "
                if "1" in title:
                    title_str_sum=title_str+data+" Summary"
            elif "url" in title:
                url_str=url_str+data

        #print(title_str)
        title_str= title_str[:-3]
        source=title_str+", "+url_str
        #print(res)
        datas[index]="source: "+str(source)+"\nresult: "+res.page_content
        logger.info("Result obtained from vdb - Loaded: "+str(res))

        #print("source: "+res.metadata['url']+"\nresult: "+res.page_content)
    for data in datas.values():
        out=out+data+"\n\n"
    logger.info("Querying Vector DB in "+ mode+": "+ query+" Done")
    return out



if __name__=="__main__":
    save_vdb()
    #data=query_vdb("What is Operational Data in CDB",mode="max_marginal_relevance_search",top_result=2)
    #print(data)
