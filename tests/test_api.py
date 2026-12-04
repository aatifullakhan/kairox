from fastapi.testclient import TestClient

from app.main import app

# Entering the TestClient as a context manager runs FastAPI's startup event
# (which creates the database tables) before any test executes.
client = TestClient(app)
client.__enter__()


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ingest_and_pipeline_runs_in_background():
    payload = {
        "url": "https://youtube.com/watch?v=abc123",
        "title": "Ten Editing Tricks Every Creator Needs",
        "channel": "CompetitorChannel",
        "description": "A breakdown of ten editing tricks for faster turnaround.",
    }
    response = client.post("/videos", json=payload)
    assert response.status_code == 201
    video = response.json()
    assert video["title"] == payload["title"]
    video_id = video["id"]

    # TestClient runs the request's background tasks to completion before
    # returning control here, so the pipeline (transcribe -> analyze) has
    # already finished.
    detail = client.get(f"/videos/{video_id}")
    assert detail.status_code == 200
    assert detail.json()["transcript"]

    insights = client.get(f"/videos/{video_id}/insights")
    assert insights.status_code == 200
    body = insights.json()
    assert body["video_id"] == video_id
    assert body["seo_score"] >= 0
    assert isinstance(body["top_keywords"], list)


def test_list_videos_returns_newest_first():
    client.post(
        "/videos",
        json={
            "url": "https://youtube.com/watch?v=aaa",
            "title": "First Video",
            "channel": "ChannelA",
        },
    )
    client.post(
        "/videos",
        json={
            "url": "https://youtube.com/watch?v=bbb",
            "title": "Second Video",
            "channel": "ChannelA",
        },
    )
    response = client.get("/videos")
    assert response.status_code == 200
    videos = response.json()
    assert len(videos) >= 2
    assert videos[0]["id"] > videos[1]["id"]


def test_get_missing_video_is_404():
    response = client.get("/videos/999999")
    assert response.status_code == 404


def test_websocket_receives_video_ingested_event():
    with client.websocket_connect("/ws/events") as websocket:
        client.post(
            "/videos",
            json={
                "url": "https://youtube.com/watch?v=ws1",
                "title": "WebSocket Test Video",
                "channel": "ChannelWS",
            },
        )
        message = websocket.receive_json()
        assert message["event"] == "video_ingested"
        assert message["data"]["title"] == "WebSocket Test Video"
