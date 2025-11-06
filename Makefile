QUERY= "What is Operational Data in CDB in NSO 6.4.8?",mode="max_marginal_relevance_search"

generate_rag:
	-git clone git@github.com:NSO-developer/nso-gitbook.git resource/nso-gitbook
	python -c 'from langchain_markdown import *; save_vdb()' 

query:
	python -c 'from langchain_markdown import *; data=query_vdb($(QUERY),top_result=2); print(data)'