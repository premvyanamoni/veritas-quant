from veritas_quant.vector_store import get_or_create_table, embeddings

table = get_or_create_table()

# Imagine this is a private internal memo about a company
private_facts = [
    {"text": "INTERNAL MEMO: Veritas-Quant predicts AAPL will launch a 'Neural Ring' in late 2026.", "id": "1"},
    {"text": "CONFIDENTIAL: TSLA Gigafactory Hutto is expanding to 500 acres next month.", "id": "2"}
]

# Convert text to vectors and save
data_to_add = []
for fact in private_facts:
    data_to_add.append({
        "vector": embeddings.embed_query(fact["text"]),
        "text": fact["text"],
        "id": fact["id"]
    })

table.add(data_to_add)
print("--- PRIVATE DATA INGESTED INTO LANCEDB ---")
