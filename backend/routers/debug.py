from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

router = APIRouter()


@lru_cache(maxsize=1)
def _load_rag_index():
    from llama_index.core import StorageContext, load_index_from_storage
    from llama_index.embeddings.huggingface import HuggingFaceEmbedding

    # Resolve relative to this file: backend/routers/debug.py → cp2/llm_engine/llama_model
    llm_folder = str(Path(__file__).resolve().parents[2] / "llm_engine" / "llama_model")
    storage_context = StorageContext.from_defaults(persist_dir=llm_folder)
    return load_index_from_storage(
        storage_context,
        embed_model=HuggingFaceEmbedding(model_name="Qwen/Qwen3-Embedding-0.6b"),
    )


@router.get("/rag/retrieval")
def retrieve_chunks(
    query: str = Query(..., description="The query to retrieve chunks for"),
    top_k: int = Query(5, description="Number of top chunks to retrieve"),
):
    try:
        index = _load_rag_index()
        retriever = index.as_retriever(similarity_top_k=top_k)
        nodes = retriever.retrieve(query)
        return {
            "retrieved_chunks": [
                {
                    "page_content": node.node.text,
                    "score": node.score,
                    "metadata": node.node.metadata,
                }
                for node in nodes
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
