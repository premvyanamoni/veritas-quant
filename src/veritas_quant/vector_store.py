# In vector_store.py
import os

from dotenv import load_dotenv
from langchain_community.vectorstores import LanceDB
from langchain_voyageai import VoyageAIEmbeddings
import lancedb

load_dotenv()

# Initialize embeddings with Voyage AI
embeddings = VoyageAIEmbeddings(
    model=os.getenv("VOYAGE_MODEL", "voyage-3.5-lite"),
)


# 2. Connect to a local folder called ".lancedb"
db = lancedb.connect(".lancedb")

def get_or_create_table():
    """
    Ensures our 'private_reports' table exists.
    """
    table_name = "private_reports"
    if table_name not in db.table_names():
        # Create a dummy entry to initialize the schema
        return db.create_table(table_name, data=[
            {"vector": embeddings.embed_query("init"), "text": "initialization", "id": "0"}
        ])
    return db.open_table(table_name)

# 3. Create a Search Function
def search_private_data(query: str):
    table = get_or_create_table()
    # Search for the top 2 most relevant "private" facts
    results = table.search(embeddings.embed_query(query)).limit(5).to_list()
    return [r["text"] for r in results if r["text"] != "initialization"]
