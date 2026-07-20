QUERY= "What is Operational Data in CDB in NSO 6.4.8?"

pull_repo:
	-git clone https://github.com/NSO-developer/nso-gitbook.git

generate_rag: pull_repo
	python -c 'from langchain_markdown import *; save_vdb()' 

query:
	python -c 'from langchain_markdown import *; data=query_vdb($(QUERY),top_result=4); print(data)'
