"""Original pipeline fixture; no real provider, source execution or network."""
def test_native_profile_cannot_use_python_mock(pipeline):
    r = pipeline.run({"id":"native1", "text":"build Rust", "language":"rust"})
    assert r["status"] == "failed"
    assert "NOT CHECKED" in r["reason"]
    assert "artifact" not in r

def test_review_is_not_invented(pipeline):
    r = pipeline.run({"id":"review1", "text":"build a quote checker"})
    assert r["proof"]["scope"] == "mock-static"
    assert r["proof"]["review"]["verdict"] == "NOT CHECKED"
