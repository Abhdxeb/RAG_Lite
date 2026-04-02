import sys
current_path = __file__.replace('\\', '/')
backend_path = current_path.replace('/auto_vectorization.py', '')
#print(backend_path)

from backend.scripts.process_document import process_vector_saving
from backend.app.config import default_vector_saving_collection
from backend.scripts.process_document import extract_failed_files

#result = process_vector_saving(specified_collection_name=default_vector_saving_collection)
result = process_vector_saving(specified_collection_name="csv_test")
