from app.ingestion.source import MockSource
from app.ingestion.pipeline import IngestionPipeline

def test_pipeline_mock_success(db_session):
    adapter = MockSource(mode="SUCCESS")
    pipeline = IngestionPipeline(db=db_session, source_adapter=adapter)
    result = pipeline.run()

    assert result.status == "SUCCESS"
    assert result.jobs_found == 2
    assert result.jobs_inserted == 2
    assert result.jobs_updated == 0

    # Second run should update 2, insert 0 (Deduplication)
    result2 = pipeline.run()
    assert result2.status == "SUCCESS"
    assert result2.jobs_inserted == 0
    assert result2.jobs_updated == 2

def test_pipeline_mock_429_rate_limit(db_session):
    adapter = MockSource(mode="429")
    pipeline = IngestionPipeline(db=db_session, source_adapter=adapter)
    result = pipeline.run()

    assert result.status == "FAILED"
    assert "Rate limit" in result.error_message

def test_pipeline_mock_500_server_error(db_session):
    adapter = MockSource(mode="500")
    pipeline = IngestionPipeline(db=db_session, source_adapter=adapter)
    result = pipeline.run()

    assert result.status == "FAILED"
    assert "500" in result.error_message

def test_pipeline_mock_timeout(db_session):
    adapter = MockSource(mode="TIMEOUT")
    pipeline = IngestionPipeline(db=db_session, source_adapter=adapter)
    result = pipeline.run()

    assert result.status == "FAILED"
    assert "timed out" in result.error_message.lower()

def test_pipeline_mock_empty_response(db_session):
    adapter = MockSource(mode="EMPTY")
    pipeline = IngestionPipeline(db=db_session, source_adapter=adapter)
    result = pipeline.run()

    assert result.status == "DEGRADED"
    assert result.jobs_found == 0
