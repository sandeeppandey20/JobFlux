def test_get_dashboard_html(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "JobPulse" in response.text
    assert "html" in response.headers["content-type"]

def test_api_jobs_empty(client):
    response = client.get("/api/jobs")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["jobs"] == []

def test_api_trigger_ingestion_and_get_jobs(client):
    # Trigger mock ingestion
    ingest_res = client.post("/api/ingest?source_type=mock_success")
    assert ingest_res.status_code == 200
    ingest_data = ingest_res.json()
    assert ingest_data["status"] == "SUCCESS"
    assert ingest_data["jobs_inserted"] == 2

    # Fetch jobs
    jobs_res = client.get("/api/jobs")
    assert jobs_res.status_code == 200
    jobs_data = jobs_res.json()
    assert jobs_data["total"] == 2
    
    # Fetch job detail
    job_id = jobs_data["jobs"][0]["id"]
    detail_res = client.get(f"/api/jobs/{job_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["id"] == job_id

def test_api_stats_and_health(client):
    stats_res = client.get("/api/stats")
    assert stats_res.status_code == 200
    assert "total_jobs" in stats_res.json()

    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] in ("HEALTHY", "DEGRADED", "FAILED")

    source_health_res = client.get("/api/source-health")
    assert source_health_res.status_code == 200
    assert isinstance(source_health_res.json(), list)
