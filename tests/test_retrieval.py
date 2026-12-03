from backend.retrieval import load_kb_entries, retrieve_relevant_entries


def test_kb_has_original_plus_additional_entries():
    entries, kb_hash = load_kb_entries()
    assert len(entries) >= 15
    assert len(kb_hash) == 64
    ids = {e["id"] for e in entries}
    for required in ("kb-001", "kb-002", "kb-003", "kb-004", "kb-005"):
        assert required in ids


def test_retrieval_relevance_english_and_hinglish():
    brew_hits = retrieve_relevant_entries("How do I make cold brew at home?", top_k=3)
    assert any(e["id"] == "kb-002" for e in brew_hits)

    med_hits = retrieve_relevant_entries("Is it okay to drink coffee during pregnancy?", top_k=3)
    assert any(e["id"] == "kb-003" for e in med_hits)

    hinglish_hits = retrieve_relevant_entries("Cold brew kitne din chalega?", top_k=3)
    assert any(e["id"] == "kb-001" for e in hinglish_hits)


def test_retrieval_off_topic_returns_empty():
    hits = retrieve_relevant_entries("Who won the IPL?", top_k=3)
    assert hits == []
