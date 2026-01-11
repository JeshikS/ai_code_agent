import chromadb
from chromadb.config import Settings

client = chromadb.Client(
    Settings(persist_directory="/chroma")
)

prefs = client.get_or_create_collection("prefs")


def save_preference(question, answer):
    text = f"When the user asks: '{question}', reply with: '{answer}'"
    prefs.add(
        documents=[text],
        ids=[text]
    )


def load_preferences(query):
    r = prefs.query(query_texts=[query], n_results=5)
    return r["documents"][0] if r["documents"] else []


def delete_by_text(text):
    prefs.delete(ids=[text])
