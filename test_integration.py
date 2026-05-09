#!/usr/bin/env python
"""Quick integration test for batch processing updates"""

from config.settings import Settings
from data.exporter import DataExporter
from scraper.batch_processor import BatchProcessor
from scraper.pipeline import ScrapingPipeline

def test_integration():
    print("=" * 60)
    print("Integration Test - Batch Processing Modules")
    print("=" * 60)
    
    # Test 1: Settings
    settings = Settings()
    print(f"✓ Settings initialized")
    print(f"  - headless: {settings.headless}")
    print(f"  - batch_size: {settings.batch_size}")
    assert settings.headless == True, "headless should be True"
    assert settings.batch_size == 10, "batch_size should default to 10"
    
    # Test 2: Exporter
    exporter = DataExporter(settings)
    print(f"✓ DataExporter initialized")
    assert hasattr(exporter, "export_processed_urls"), "Missing export_processed_urls"
    assert hasattr(exporter, "export_failed_urls"), "Missing export_failed_urls"
    assert hasattr(exporter, "load_urls_from_csv"), "Missing load_urls_from_csv"
    print(f"  - export_processed_urls: ✓")
    print(f"  - export_failed_urls: ✓")
    print(f"  - load_urls_from_csv: ✓")
    
    # Test 3: BatchProcessor
    batch = BatchProcessor(settings)
    print(f"✓ BatchProcessor initialized")
    assert hasattr(batch, "process_failed_urls"), "Missing process_failed_urls"
    
    # Test 4: Pipeline
    pipeline = ScrapingPipeline(settings)
    print(f"✓ ScrapingPipeline initialized")
    
    print()
    print("=" * 60)
    print("✅ All integration tests passed!")
    print("=" * 60)

if __name__ == "__main__":
    test_integration()
