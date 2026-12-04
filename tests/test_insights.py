from app.insights import analyze, extract_keywords, seo_score, suggest_tags
from app.transcription import fake_transcribe


def test_fake_transcribe_is_deterministic():
    t1 = fake_transcribe("How to Edit Faster in Premiere Pro", "A short editing guide.")
    t2 = fake_transcribe("How to Edit Faster in Premiere Pro", "A short editing guide.")
    assert t1 == t2
    assert "editing guide" in t1


def test_fake_transcribe_varies_with_title():
    t1 = fake_transcribe("How to Edit Faster in Premiere Pro", "")
    t2 = fake_transcribe("Why Your Thumbnails Are Failing", "")
    assert t1 != t2


def test_extract_keywords_skips_stopwords():
    text = "The retention curve and the hook are the most important part of the video"
    keywords = extract_keywords(text, top_n=5)
    assert "the" not in keywords
    assert "and" not in keywords
    assert "retention" in keywords


def test_suggest_tags_are_hashtags():
    tags = suggest_tags("Retention Hooks", "retention hooks matter a lot for retention")
    assert all(tag.startswith("#") for tag in tags)
    assert any("retention" in tag for tag in tags)


def test_seo_score_rewards_title_and_description():
    good = seo_score(
        "Five Retention Hooks That Actually Work",
        "A deep dive into the retention hooks top creators use every single video.",
        "word " * 200,
    )
    bad = seo_score("x", "", "")
    assert good > bad
    assert 0 <= bad <= 100
    assert 0 <= good <= 100


def test_analyze_returns_expected_shape():
    result = analyze("Retention Hooks", "about retention", "retention hooks drive retention")
    assert set(result) == {
        "word_count",
        "top_keywords",
        "suggested_tags",
        "seo_score",
        "summary",
    }
    assert result["word_count"] == 4
