import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from routers.debug import router  # noqa: E402

# Minimal app with only the debug router to avoid importing heavyweight AI deps.
_app = FastAPI()
_app.include_router(router, prefix="/debug")
client = TestClient(_app)


@pytest.mark.parametrize(
    "query, expected_keywords, page_hint",
    [
        # Test 1: Targeting Executive Order 14028 context on Page 3
        (
            "What Executive Order directed the creation of the standard incident response playbooks?",
            ["Executive Order 14028", "FCEB", "procedures", "(playbook)"],
            3,
        ),
        # Test 2: Targeting Operational Security (OPSEC) on Page 9
        (
            "What operational security measures should be taken to avoid tipping off an attacker during incident response?",
            ["tipping off", "malware samples", "hardened workstations", "out-of-band"],
            9,
        ),
        # Test 3: Targeting Incident Response Checklist Phase 4 items on Pages 27-28
        (
            "What are the step 4 checklist items for performing technical analysis during detection and analysis?",
            ["lateral movement", "spearphishing", "data exfiltration", "credential access"],
            27,
        ),
    ],
)
def test_isolated_rag_retrieval_chunks(query, expected_keywords, page_hint):
    """
    Validates that the isolated RAG retrieval phase pulls the correct factual
    chunks out of the playbook embedding vector database.
    """
    response = client.get("/debug/rag/retrieval", params={"query": query, "top_k": 5})

    assert response.status_code == 200
    data = response.json()

    retrieved_chunks = data["retrieved_chunks"]
    assert len(retrieved_chunks) > 0, f"No chunks were retrieved for query: '{query}'"

    combined_chunk_text = " ".join([chunk["page_content"] for chunk in retrieved_chunks])

    for keyword in expected_keywords:
        assert keyword.lower() in combined_chunk_text.lower(), (
            f"Failing Query: '{query}'\n"
            f"Missing expected chunk marker: '{keyword}' from Playbook Page ~{page_hint}.\n"
            f"Instead retrieved text looked like: {combined_chunk_text[:300]}..."
        )
