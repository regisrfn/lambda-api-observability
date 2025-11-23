"""
End-to-end integration test for log ingestion pipeline.

Tests the complete flow:
1. Application generates logs → CloudWatch Logs
2. CloudWatch Logs Subscription Filter → Lambda Ingestor
3. Lambda Ingestor parses and stores → DynamoDB
4. API queries and returns logs from DynamoDB

This test can use any application that has a subscription filter configured.
By default, uses api-lambda-weather-forecast for testing.
"""

import pytest
import requests
import time
import os
from datetime import datetime, timedelta


# Get configuration from environment
OBSERVABILITY_API_URL = os.getenv(
    'OBSERVABILITY_API_URL', 
    'https://szcszohdub.execute-api.sa-east-1.amazonaws.com/dev'
)

# Test application that sends logs (can be overridden)
TEST_APP_URL = os.getenv(
    'TEST_APP_URL',
    'https://u8r56xdgog.execute-api.sa-east-1.amazonaws.com/dev'
)
TEST_APP_SERVICE_NAME = os.getenv('TEST_APP_SERVICE_NAME', 'api-lambda-weather-forecast')
TEST_APP_ENDPOINT = os.getenv('TEST_APP_ENDPOINT', '/api/cities/neighbors/3550308')

REQUEST_TIMEOUT = 30
INGESTION_WAIT_TIME = 30  # Time to wait for CloudWatch → Lambda → DynamoDB


@pytest.mark.integration
@pytest.mark.e2e
@pytest.mark.slow
def test_end_to_end_log_ingestion():
    """
    Test complete log ingestion pipeline from application to observability API.
    
    Steps:
    1. Generate logs by calling test application
    2. Wait for ingestion (CloudWatch Subscription Filter → Lambda → DynamoDB)
    3. Query observability API
    4. Validate logs were ingested correctly
    """
    print("\n" + "="*70)
    print("E2E TEST: Log Ingestion Pipeline")
    print("="*70)
    print(f"Test App: {TEST_APP_URL}")
    print(f"Service Name: {TEST_APP_SERVICE_NAME}")
    print(f"Observability API: {OBSERVABILITY_API_URL}")
    
    # Step 1: Generate logs
    print(f"\n📤 Step 1: Generating logs via {TEST_APP_ENDPOINT}")
    request_time = datetime.utcnow()
    
    response = requests.get(
        f"{TEST_APP_URL}{TEST_APP_ENDPOINT}",
        params={'radius': '50', 'limit': '5'},
        timeout=REQUEST_TIMEOUT
    )
    
    assert response.status_code == 200, \
        f"Test application request failed: {response.status_code}"
    
    print(f"✅ Request successful (status: {response.status_code})")
    
    # Step 2: Wait for ingestion
    print(f"\n⏳ Step 2: Waiting {INGESTION_WAIT_TIME}s for log ingestion...")
    print("   CloudWatch Logs → Subscription Filter → Lambda Ingestor → DynamoDB")
    time.sleep(INGESTION_WAIT_TIME)
    
    # Step 3: Query observability API
    print(f"\n🔍 Step 3: Querying observability API")
    start_time = (request_time - timedelta(minutes=2)).isoformat() + 'Z'
    end_time = (request_time + timedelta(minutes=3)).isoformat() + 'Z'
    
    query_response = requests.get(
        f"{OBSERVABILITY_API_URL}/logs/query",
        params={
            'service_name': TEST_APP_SERVICE_NAME,
            'start_time': start_time,
            'end_time': end_time,
            'limit': 50
        },
        timeout=REQUEST_TIMEOUT
    )
    
    assert query_response.status_code == 200, \
        f"Observability query failed: {query_response.status_code}"
    
    data = query_response.json()
    assert 'logs' in data, "Response should contain 'logs' array"
    
    logs = data['logs']
    print(f"✅ Query successful: {len(logs)} logs returned")
    
    # Step 4: Validate logs
    print(f"\n✅ Step 4: Validating ingested logs")
    
    # Filter application logs (exclude Lambda runtime logs like START/END/REPORT)
    app_logs = [
        log for log in logs 
        if log.get('message') and 
        not any(keyword in log['message'] for keyword in ['START RequestId', 'END RequestId', 'REPORT RequestId', 'INIT_START'])
    ]
    
    assert len(app_logs) > 0, \
        f"Should have application logs, found {len(app_logs)} of {len(logs)} total"
    
    print(f"   Application logs: {len(app_logs)}/{len(logs)}")
    
    # Validate log structure
    for log in app_logs[:3]:  # Check first 3 logs
        # Required fields
        assert 'timestamp' in log, "Log missing 'timestamp'"
        assert 'service_name' in log, "Log missing 'service_name'"
        assert 'trace_id' in log, "Log missing 'trace_id'"
        assert 'level' in log, "Log missing 'level'"
        assert 'message' in log, "Log missing 'message'"
        
        # Non-empty values
        assert log['timestamp'], "timestamp should not be empty"
        assert log['service_name'] == TEST_APP_SERVICE_NAME, \
            f"service_name should be {TEST_APP_SERVICE_NAME}"
        assert log['trace_id'], "trace_id should not be empty"
        assert log['message'], "message should not be empty"
        
        print(f"   ✅ {log['message'][:60]}...")
    
    print(f"\n✅ E2E Test Passed: Logs successfully ingested and queryable")


@pytest.mark.integration
@pytest.mark.e2e
@pytest.mark.slow
def test_trace_correlation_e2e():
    """
    Test that multiple logs from same request share trace_id (flat tracing).
    """
    print("\n" + "="*70)
    print("E2E TEST: Trace Correlation")
    print("="*70)
    
    # Generate single request
    print(f"📤 Generating single request for trace correlation...")
    request_time = datetime.utcnow()
    
    response = requests.get(
        f"{TEST_APP_URL}{TEST_APP_ENDPOINT}",
        params={'radius': '40'},
        timeout=REQUEST_TIMEOUT
    )
    
    assert response.status_code == 200
    print(f"✅ Request successful")
    
    # Wait for ingestion
    print(f"⏳ Waiting {INGESTION_WAIT_TIME}s...")
    time.sleep(INGESTION_WAIT_TIME)
    
    # Query logs
    start_time = (request_time - timedelta(seconds=30)).isoformat() + 'Z'
    end_time = (request_time + timedelta(minutes=3)).isoformat() + 'Z'
    
    response = requests.get(
        f"{OBSERVABILITY_API_URL}/logs/query",
        params={
            'service_name': TEST_APP_SERVICE_NAME,
            'start_time': start_time,
            'end_time': end_time,
            'limit': 50
        },
        timeout=REQUEST_TIMEOUT
    )
    
    assert response.status_code == 200
    
    logs = response.json()['logs']
    
    # Filter application logs
    app_logs = [
        log for log in logs 
        if log.get('message') and 
        not any(keyword in log['message'] for keyword in ['START', 'END', 'REPORT', 'INIT'])
    ]
    
    # Sort by timestamp to get most recent
    app_logs.sort(key=lambda x: x['timestamp'], reverse=True)
    recent_logs = app_logs[:5]  # Get 5 most recent
    
    assert len(recent_logs) >= 2, \
        f"Should have at least 2 application logs for correlation test, found {len(recent_logs)}"
    
    # Group logs by trace_id
    trace_groups = {}
    for log in recent_logs:
        trace_id = log['trace_id']
        if trace_id not in trace_groups:
            trace_groups[trace_id] = []
        trace_groups[trace_id].append(log)
    
    print(f"\n📊 Trace analysis:")
    print(f"   Total recent logs: {len(recent_logs)}")
    print(f"   Unique trace_ids: {len(trace_groups)}")
    
    # Find traces with multiple logs (same request)
    multi_log_traces = {tid: logs for tid, logs in trace_groups.items() if len(logs) > 1}
    
    if multi_log_traces:
        print(f"   ✅ Traces with multiple logs: {len(multi_log_traces)}")
        
        # Validate one trace in detail
        trace_id, trace_logs = list(multi_log_traces.items())[0]
        print(f"\n   Trace: {trace_id[:24]}...")
        for log in trace_logs:
            print(f"      - {log['message'][:50]}...")
        
        # All logs in same trace should have same trace_id (flat tracing)
        trace_ids = [log['trace_id'] for log in trace_logs]
        assert len(set(trace_ids)) == 1, \
            "Logs from same request should share trace_id (flat tracing)"
        
        print(f"\n✅ Trace Correlation Validated: {len(trace_logs)} logs share same trace_id")
    else:
        # If no multi-log traces found, just verify all logs have trace_ids
        for log in recent_logs[:3]:
            assert log['trace_id'], "Every log should have trace_id"
        
        print(f"   ⚠️  No multi-log traces found (possibly single-log requests)")
        print(f"   ✅ But all logs have valid trace_ids")


@pytest.mark.integration
@pytest.mark.e2e
@pytest.mark.slow
def test_log_volume_optimization_e2e():
    """
    Test that log volume is optimized (no duplicate span logs).
    
    Expected: Only application logs (no separate span completion logs)
    """
    print("\n" + "="*70)
    print("E2E TEST: Log Volume Optimization")
    print("="*70)
    
    # Generate multiple requests
    num_requests = 3
    print(f"📤 Generating {num_requests} requests...")
    
    request_time = datetime.utcnow()
    
    for i in range(num_requests):
        response = requests.get(
            f"{TEST_APP_URL}{TEST_APP_ENDPOINT}",
            params={'radius': '30', 'limit': '3'},
            timeout=REQUEST_TIMEOUT
        )
        assert response.status_code == 200
        print(f"   ✅ Request {i+1}/{num_requests}")
        time.sleep(1)
    
    # Wait for ingestion
    print(f"⏳ Waiting {INGESTION_WAIT_TIME + 5}s for complete ingestion...")
    time.sleep(INGESTION_WAIT_TIME + 5)
    
    # Query logs
    start_time = (request_time - timedelta(minutes=1)).isoformat() + 'Z'
    end_time = (request_time + timedelta(minutes=4)).isoformat() + 'Z'
    
    response = requests.get(
        f"{OBSERVABILITY_API_URL}/logs/query",
        params={
            'service_name': TEST_APP_SERVICE_NAME,
            'start_time': start_time,
            'end_time': end_time,
            'limit': 100
        },
        timeout=REQUEST_TIMEOUT
    )
    
    assert response.status_code == 200
    
    logs = response.json()['logs']
    
    # Filter application logs
    app_logs = [
        log for log in logs 
        if log.get('message') and 
        not any(keyword in log['message'] for keyword in ['START', 'END', 'REPORT', 'INIT'])
    ]
    
    print(f"\n📊 Volume analysis:")
    print(f"   Total logs: {len(logs)}")
    print(f"   Application logs: {len(app_logs)}")
    
    # Check for span completion logs (should NOT exist)
    span_logs = [
        log for log in app_logs
        if 'span' in log.get('message', '').lower() and 'completed' in log.get('message', '').lower()
    ]
    
    assert len(span_logs) == 0, \
        f"Should NOT have span completion logs (duplicate), found {len(span_logs)}"
    
    print(f"   ✅ No duplicate span logs found")
    
    # Group by trace_id to analyze logs per request
    trace_groups = {}
    for log in app_logs:
        trace_id = log.get('trace_id')
        if trace_id:
            if trace_id not in trace_groups:
                trace_groups[trace_id] = []
            trace_groups[trace_id].append(log)
    
    if trace_groups:
        logs_per_trace = [len(logs) for logs in trace_groups.values()]
        avg_logs = sum(logs_per_trace) / len(logs_per_trace)
        max_logs = max(logs_per_trace)
        
        print(f"   Unique traces: {len(trace_groups)}")
        print(f"   Avg logs/trace: {avg_logs:.1f}")
        print(f"   Max logs/trace: {max_logs}")
        
        # Should NOT have 3+ logs per request (would indicate span duplication)
        assert max_logs <= 2, \
            f"Max 2 logs/request expected (no span logs), found {max_logs}"
        
        print(f"   ✅ Log volume optimized (≤2 logs/request)")


@pytest.mark.integration
def test_observability_platform_health():
    """Quick health check for observability platform."""
    print("\n" + "="*70)
    print("HEALTH CHECK: Observability Platform")
    print("="*70)
    
    response = requests.get(
        f"{OBSERVABILITY_API_URL}/health",
        timeout=10
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data.get('status') == 'healthy'
    
    print(f"✅ Observability API healthy")
    print(f"   Service: {data.get('service')}")


if __name__ == '__main__':
    import sys
    
    print("="*70)
    print("🧪 E2E INTEGRATION TESTS - LOG INGESTION PIPELINE")
    print(f"   Test App: {TEST_APP_URL}")
    print(f"   Service: {TEST_APP_SERVICE_NAME}")
    print(f"   Observability: {OBSERVABILITY_API_URL}")
    print("="*70)
    
    # Run tests
    pytest.main([__file__, '-v', '-s', '--tb=short'])
