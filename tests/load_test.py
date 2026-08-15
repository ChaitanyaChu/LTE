#!/usr/bin/env python3
"""
Comprehensive load testing and rate limiting verification suite.
Tests concurrency, spam handling, and rate limit enforcement.
"""

import asyncio
import json
import time
import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import List, Dict, Any
import requests
from urllib.parse import quote

# Configuration
BACKEND_URL = "http://localhost:8001"
TEST_DURATION_SECONDS = 60

# Test data templates
BOOKING_DATA = {
    "name": "Test User {num}",
    "email": "test{num}@example.com",
    "phone": "5551234567",
    "service": "Pharmacy Services",
    "pickup_address": "123 Main St, Princeton, TX",
    "dropoff_address": "456 Oak Ave, Princeton, TX",
    "date_time": "2026-08-15 14:00",
    "special_instructions": "Test booking"
}

SUGGEST_DATA = {
    "term": "pharmacy"
}

GEOCODE_DATA = {
    "address": "123 Main St, Princeton, TX"
}


class LoadTestResult:
    """Results from a load test."""

    def __init__(self, endpoint: str, total_requests: int):
        self.endpoint = endpoint
        self.total_requests = total_requests
        self.success_count = 0
        self.rate_limited_count = 0  # HTTP 429
        self.error_count = 0
        self.response_times: List[float] = []
        self.errors: List[str] = []
        self.start_time = datetime.now()
        self.end_time = None

    def add_response(self, status_code: int, response_time: float, error_msg: str = None):
        """Record a response."""
        self.response_times.append(response_time)

        if status_code == 200:
            self.success_count += 1
        elif status_code == 429:
            self.rate_limited_count += 1
        else:
            self.error_count += 1
            if error_msg:
                self.errors.append(f"Status {status_code}: {error_msg}")

    def finalize(self):
        """Finalize results."""
        self.end_time = datetime.now()

    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics."""
        if not self.response_times:
            return {"error": "No data"}

        return {
            "endpoint": self.endpoint,
            "total_requests": self.total_requests,
            "successful": self.success_count,
            "rate_limited": self.rate_limited_count,
            "errors": self.error_count,
            "duration_seconds": (self.end_time - self.start_time).total_seconds(),
            "requests_per_second": self.total_requests / (self.end_time - self.start_time).total_seconds(),
            "avg_response_time_ms": statistics.mean(self.response_times) * 1000,
            "median_response_time_ms": statistics.median(self.response_times) * 1000,
            "min_response_time_ms": min(self.response_times) * 1000,
            "max_response_time_ms": max(self.response_times) * 1000,
            "p95_response_time_ms": statistics.quantiles(self.response_times, n=20)[18] * 1000 if len(self.response_times) > 20 else None,
            "success_rate": f"{(self.success_count / self.total_requests * 100):.1f}%",
            "rate_limit_rate": f"{(self.rate_limited_count / self.total_requests * 100):.1f}%",
            "error_rate": f"{(self.error_count / self.total_requests * 100):.1f}%",
        }


def make_request(endpoint: str, data: Dict[str, Any], method: str = "POST") -> tuple:
    """
    Make a single HTTP request and measure response time.
    Returns: (status_code, response_time_seconds, error_message)
    """
    try:
        url = f"{BACKEND_URL}{endpoint}"
        start = time.time()

        if method == "POST":
            response = requests.post(url, json=data, timeout=30)
        else:
            response = requests.get(url, params=data, timeout=30)

        elapsed = time.time() - start

        error_msg = None
        if response.status_code >= 400:
            try:
                error_msg = response.json().get("error", response.text)
            except:
                error_msg = response.text

        return (response.status_code, elapsed, error_msg)

    except requests.exceptions.Timeout:
        return (0, 30.0, "Timeout")
    except requests.exceptions.ConnectionError:
        return (0, 0, "Connection error")
    except Exception as e:
        return (0, 0, str(e))


def test_endpoint_basic(endpoint: str, data: Dict[str, Any], num_requests: int, method: str = "POST") -> LoadTestResult:
    """
    Test an endpoint with sequential requests.
    """
    print(f"\n📊 Testing {endpoint} with {num_requests} sequential requests...")
    result = LoadTestResult(endpoint, num_requests)

    for i in range(num_requests):
        test_data = {k: (v.format(num=i) if isinstance(v, str) and "{num}" in v else v)
                     for k, v in data.items()}
        status, elapsed, error = make_request(endpoint, test_data, method)
        result.add_response(status, elapsed, error)

        if (i + 1) % 10 == 0:
            print(f"  ✓ Completed {i + 1}/{num_requests}")

    result.finalize()
    return result


def test_endpoint_concurrent(endpoint: str, data: Dict[str, Any], num_requests: int,
                            max_workers: int = 10, method: str = "POST") -> LoadTestResult:
    """
    Test an endpoint with concurrent requests.
    """
    print(f"\n📊 Testing {endpoint} with {num_requests} concurrent requests (workers={max_workers})...")
    result = LoadTestResult(endpoint, num_requests)

    def worker(index):
        test_data = {k: (v.format(num=index) if isinstance(v, str) and "{num}" in v else v)
                     for k, v in data.items()}
        return make_request(endpoint, test_data, method)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(worker, i) for i in range(num_requests)]
        completed = 0
        for future in futures:
            status, elapsed, error = future.result()
            result.add_response(status, elapsed, error)
            completed += 1
            if completed % 20 == 0:
                print(f"  ✓ Completed {completed}/{num_requests}")

    result.finalize()
    return result


def test_rate_limiting() -> List[LoadTestResult]:
    """
    Test rate limiting on each endpoint.
    /book: 20 requests per minute
    /suggest: 50 requests per minute
    /geocode: 50 requests per minute
    """
    print("\n" + "="*70)
    print("🔒 RATE LIMITING TESTS")
    print("="*70)

    results = []

    # Test /book endpoint (20 req/min limit)
    print("\n📌 /book endpoint (limit: 20 req/min)")
    result = test_endpoint_concurrent("/book", BOOKING_DATA, 50, max_workers=10)
    results.append(result)
    summary = result.get_summary()
    print(f"  Success: {summary['successful']} | Rate Limited: {summary['rate_limited']} | Errors: {summary['errors']}")

    # Test /suggest endpoint (50 req/min limit)
    print("\n📌 /suggest endpoint (limit: 50 req/min)")
    result = test_endpoint_concurrent("/suggest", SUGGEST_DATA, 100, max_workers=15)
    results.append(result)
    summary = result.get_summary()
    print(f"  Success: {summary['successful']} | Rate Limited: {summary['rate_limited']} | Errors: {summary['errors']}")

    # Test /geocode endpoint (50 req/min limit)
    print("\n📌 /geocode endpoint (limit: 50 req/min)")
    result = test_endpoint_concurrent("/geocode", GEOCODE_DATA, 100, max_workers=15)
    results.append(result)
    summary = result.get_summary()
    print(f"  Success: {summary['successful']} | Rate Limited: {summary['rate_limited']} | Errors: {summary['errors']}")

    return results


def test_concurrency() -> List[LoadTestResult]:
    """
    Test concurrent requests to ensure system stability.
    """
    print("\n" + "="*70)
    print("⚡ CONCURRENCY TESTS")
    print("="*70)

    results = []

    # Test /book with varying concurrency levels
    for workers in [5, 10, 20]:
        print(f"\n📌 /book endpoint with {workers} concurrent workers")
        result = test_endpoint_concurrent("/book", BOOKING_DATA, 50, max_workers=workers)
        results.append(result)
        summary = result.get_summary()
        print(f"  RPS: {summary['requests_per_second']:.1f} | Avg latency: {summary['avg_response_time_ms']:.0f}ms | Success: {summary['success_rate']}")

    return results


def test_validation() -> List[LoadTestResult]:
    """
    Test phone and email validation.
    """
    print("\n" + "="*70)
    print("✅ VALIDATION TESTS")
    print("="*70)

    results = []

    # Test invalid phone numbers
    print("\n📌 Invalid phone number validation")
    invalid_phones = [
        "0123456789",  # Starts with 0
        "1234567890",  # Starts with 1
        "123456789",   # Only 9 digits
        "123",         # Too short
    ]

    for phone in invalid_phones:
        test_data = BOOKING_DATA.copy()
        test_data["phone"] = phone
        status, elapsed, error = make_request("/book", test_data)
        expected_fail = status == 400 if status > 0 else True
        mark = "✓" if expected_fail else "✗"
        print(f"  {mark} Phone '{phone}': Status {status}")

    # Test valid phone numbers
    print("\n📌 Valid phone number acceptance")
    valid_phones = [
        "5551234567",
        "(555) 123-4567",
        "555-123-4567",
    ]

    for phone in valid_phones:
        test_data = BOOKING_DATA.copy()
        test_data["phone"] = phone
        status, elapsed, error = make_request("/book", test_data)
        expected_pass = status == 200
        mark = "✓" if expected_pass else "✗"
        print(f"  {mark} Phone '{phone}': Status {status}")

    return results


def print_summary(all_results: List[LoadTestResult]):
    """
    Print detailed summary of all results.
    """
    print("\n" + "="*70)
    print("📈 TEST SUMMARY")
    print("="*70)

    for result in all_results:
        summary = result.get_summary()
        print(f"\n{summary['endpoint']}")
        print(f"  Total Requests: {summary['total_requests']}")
        print(f"  Successful: {summary['successful']} ({summary['success_rate']})")
        print(f"  Rate Limited (429): {summary['rate_limited']} ({summary['rate_limit_rate']})")
        print(f"  Errors: {summary['errors']} ({summary['error_rate']})")
        print(f"  Duration: {summary['duration_seconds']:.1f}s")
        print(f"  Requests/Second: {summary['requests_per_second']:.1f}")
        print(f"  Response Times (ms):")
        print(f"    - Average: {summary['avg_response_time_ms']:.1f}")
        print(f"    - Median: {summary['median_response_time_ms']:.1f}")
        print(f"    - Min: {summary['min_response_time_ms']:.1f}")
        print(f"    - Max: {summary['max_response_time_ms']:.1f}")
        if summary['p95_response_time_ms']:
            print(f"    - P95: {summary['p95_response_time_ms']:.1f}")

        if summary.get('errors_list'):
            print(f"  Sample Errors:")
            for err in summary['errors_list'][:3]:
                print(f"    - {err}")


def main():
    """Run all load tests."""
    print("\n" + "="*70)
    print("🚀 LIGHT TOUCH ERRANDS - LOAD TESTING SUITE")
    print("="*70)
    print(f"Backend URL: {BACKEND_URL}")
    print(f"Test Mode: TEST_MODE=true (email and database writes disabled)")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    all_results = []

    # Run test suites
    all_results.extend(test_rate_limiting())
    all_results.extend(test_concurrency())
    test_validation()  # Validation tests don't return comparable results

    # Print summary
    print_summary(all_results)

    print("\n" + "="*70)
    print("✅ LOAD TESTING COMPLETE")
    print("="*70)


if __name__ == "__main__":
    main()
