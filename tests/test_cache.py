from backend.cache import get_cached_answer, invalidate_cache, normalize_question, set_cached_answer


def test_cache_hit_miss_and_invalidation():
    assert normalize_question("  How much CAFFEINE?! ") == "how much caffeine"

    assert get_cached_answer("How much caffeine?", "hash1") is None

    set_cached_answer("How much caffeine?", "hash1", "150 mg per bottle.", ["kb-005"])
    hit = get_cached_answer("  how much caffeine?! ", "hash1")
    assert hit == ("150 mg per bottle.", ["kb-005"])

    # Different KB hash invalidates lookup
    assert get_cached_answer("How much caffeine?", "hash2") is None

    deleted = invalidate_cache()
    assert deleted >= 1
    assert get_cached_answer("How much caffeine?", "hash1") is None
