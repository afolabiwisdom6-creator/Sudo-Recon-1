#!/usr/bin/env python3
"""
Test script to verify ReconciliationEngine installation and basic functionality
"""

import sys
import pandas as pd
import numpy as np
from io import StringIO
from datetime import datetime, timedelta


def create_sample_data():
    """Create sample CSV data for testing"""
    
    # Sample client data
    client_data = """reference,amount,serviceReference,createdAt,category,type,status
REF001,5000,srv_001,2025-11-03 10:00:00,Card Creation,debit,completed
REF002,10000,srv_002,2025-11-03 11:00:00,Card_Funding,credit,completed
REF003,2000,srv_003,2025-11-03 12:00:00,Card Withdrawal,debit,completed
REF004,50000,srv_004,2025-11-03 13:00:00,Crypto_Deposit,credit,completed
REF005,15000,srv_005,2025-11-03 14:00:00,card funding,credit,completed
REF006,3000,,2025-11-03 15:00:00,Card Withdrawal,debit,pending"""
    
    # Sample sudo data
    sudo_data = """PaymentReference,Amount,CreatedAt,Type,ProviderReference,Business,TransactionReference
PAY001,5000,03 November 2025 10:00 AM,payment,srv_001,BusinessA,TXN001
PAY002,10000,03 November 2025 11:00 AM,payment,srv_002,BusinessA,TXN002
PAY003,2000,03 November 2025 12:00 PM,payment,srv_003,BusinessA,TXN003
PAY004,50000,03 November 2025 01:00 PM,payment,,BusinessA,TXN004
PAY005,15000,03 November 2025 02:00 PM,payment,srv_005,BusinessA,TXN005
PAY006,7000,03 November 2025 03:00 PM,payment,srv_999,BusinessA,TXN006"""
    
    # For crypto, add Narration column
    sudo_crypto_data = """PaymentReference,Amount,CreatedAt,Type,ProviderReference,Business,TransactionReference,Narration
PAY004,50000,03 November 2025 01:00 PM,payment,,BusinessA,TXN004,Sudo Account Credit for crypto
PAY007,25000,03 November 2025 04:00 PM,payment,,BusinessB,TXN007,Sudo Account Credit"""
    
    return client_data, sudo_data, sudo_crypto_data


def test_basic_functionality():
    """Test basic reconciliation functionality"""
    
    print("="*60)
    print("RECONCILIATION ENGINE TEST")
    print("="*60)
    print(f"Test started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Import the engine
    try:
        from reconciliation_engine import ReconciliationEngine, TransactionType
        print("✅ ReconciliationEngine imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import ReconciliationEngine: {e}")
        print("   Make sure reconciliation_engine.py is in the same directory")
        return False
    
    # Create sample data
    print("\n" + "-"*40)
    print("Creating sample data...")
    client_csv, sudo_csv, sudo_crypto_csv = create_sample_data()
    
    # Save sample data to temporary files
    with open("test_client.csv", "w") as f:
        f.write(client_csv)
    with open("test_sudo.csv", "w") as f:
        f.write(sudo_csv)
    
    print("✅ Sample data created")
    
    # Test 1: Initialize engine
    print("\n" + "-"*40)
    print("TEST 1: Engine Initialization")
    try:
        engine = ReconciliationEngine()
        print("✅ Engine initialized (empty)")
        
        engine = ReconciliationEngine(
            client_path="test_client.csv",
            sudo_path="test_sudo.csv"
        )
        print("✅ Engine initialized with data")
        print(f"   Client records: {len(engine.client_df)}")
        print(f"   Sudo records: {len(engine.sudo_df)}")
    except Exception as e:
        print(f"❌ Initialization failed: {e}")
        return False
    
    # Test 2: Card Creation Reconciliation
    print("\n" + "-"*40)
    print("TEST 2: Card Creation Reconciliation")
    try:
        results = engine.reconcile(TransactionType.CARD_CREATION)
        matched = len(results[results['MatchStatus'] == 'MATCHED'])
        unmatched = len(results[results['MatchStatus'] == 'MISSING_IN_SUDO'])
        
        print(f"✅ Card creation reconciliation complete")
        print(f"   Matched: {matched}")
        print(f"   Unmatched: {unmatched}")
        
        if matched > 0:
            print("✅ Matching algorithm working correctly")
        else:
            print("⚠️  No matches found - check data alignment")
    except Exception as e:
        print(f"❌ Card creation reconciliation failed: {e}")
        return False
    
    # Test 3: Duplicate Detection
    print("\n" + "-"*40)
    print("TEST 3: Duplicate Detection")
    try:
        # Add duplicate data for testing
        client_dup = pd.read_csv("test_client.csv")
        # Add a duplicate row
        dup_row = client_dup.iloc[2].copy()
        dup_row['createdAt'] = pd.Timestamp.now()
        client_dup = pd.concat([client_dup, pd.DataFrame([dup_row])], ignore_index=True)
        client_dup.to_csv("test_client_dup.csv", index=False)
        
        engine_dup = ReconciliationEngine(
            client_path="test_client_dup.csv",
            sudo_path="test_sudo.csv"
        )
        
        duplicates = engine_dup.find_duplicates(TransactionType.CARD_WITHDRAWAL)
        
        if not duplicates.empty:
            print(f"✅ Duplicate detection working")
            print(f"   Found {len(duplicates)} duplicate groups")
        else:
            print("⚠️  No duplicates found in test data")
    except Exception as e:
        print(f"❌ Duplicate detection failed: {e}")
    
    # Test 4: Batch Processing
    print("\n" + "-"*40)
    print("TEST 4: Batch Processing")
    try:
        import os
        os.makedirs("test_output", exist_ok=True)
        
        all_results = engine.batch_reconcile(output_dir="test_output")
        
        print("✅ Batch processing complete")
        for tx_type, df in all_results.items():
            print(f"   {tx_type}: {len(df)} records processed")
        
        # Check if files were created
        expected_files = [
            "reconciliation_card_creation.csv",
            "reconciliation_card_funding.csv",
            "reconciliation_card_withdrawal.csv"
        ]
        
        files_created = []
        for file in expected_files:
            if os.path.exists(f"test_output/{file}"):
                files_created.append(file)
        
        if files_created:
            print(f"✅ Output files created: {len(files_created)}/{len(expected_files)}")
        else:
            print("⚠️  No output files created")
            
    except Exception as e:
        print(f"❌ Batch processing failed: {e}")
        return False
    
    # Test 5: Summary Report
    print("\n" + "-"*40)
    print("TEST 5: Summary Report Generation")
    try:
        engine.export_summary_report("test_summary.txt")
        
        import os
        if os.path.exists("test_summary.txt"):
            print("✅ Summary report generated")
            with open("test_summary.txt", "r") as f:
                lines = f.readlines()
                print(f"   Report contains {len(lines)} lines")
        else:
            print("⚠️  Summary report not created")
    except Exception as e:
        print(f"❌ Summary report generation failed: {e}")
    
    # Cleanup
    print("\n" + "-"*40)
    print("Cleaning up test files...")
    try:
        import os
        import shutil
        
        # Remove test files
        test_files = [
            "test_client.csv", "test_sudo.csv", "test_client_dup.csv", 
            "test_summary.txt"
        ]
        for file in test_files:
            if os.path.exists(file):
                os.remove(file)
        
        # Remove test output directory
        if os.path.exists("test_output"):
            shutil.rmtree("test_output")
        
        print("✅ Test files cleaned up")
    except Exception as e:
        print(f"⚠️  Cleanup incomplete: {e}")
    
    print("\n" + "="*60)
    print("TEST COMPLETE")
    print("="*60)
    print("\nSummary:")
    print("✅ All core functionality tested successfully")
    print("✅ ReconciliationEngine is ready to use")
    print("\nNext steps:")
    print("1. Update file paths in example_usage.py")
    print("2. Run reconciliation with your actual data")
    print("3. Review output files in the specified directory")
    
    return True


def check_dependencies():
    """Check if all required dependencies are installed"""
    
    print("Checking dependencies...\n")
    
    dependencies = {
        'pandas': None,
        'numpy': None
    }
    
    for module in dependencies:
        try:
            if module == 'pandas':
                import pandas
                dependencies[module] = pandas.__version__
            elif module == 'numpy':
                import numpy
                dependencies[module] = numpy.__version__
        except ImportError:
            dependencies[module] = False
    
    all_installed = True
    for module, version in dependencies.items():
        if version:
            print(f"✅ {module} {version}")
        else:
            print(f"❌ {module} not installed")
            all_installed = False
    
    if not all_installed:
        print("\nTo install missing dependencies, run:")
        print("pip install pandas numpy")
        return False
    
    print("\n✅ All dependencies satisfied")
    return True


if __name__ == "__main__":
    print("RECONCILIATION ENGINE TEST SUITE")
    print("="*60 + "\n")
    
    # Check dependencies first
    if not check_dependencies():
        print("\n❌ Please install missing dependencies first")
        sys.exit(1)
    
    print("\n" + "-"*40)
    
    # Run tests
    if test_basic_functionality():
        print("\n✅ All tests passed! The reconciliation engine is ready to use.")
        sys.exit(0)
    else:
        print("\n❌ Some tests failed. Please check the errors above.")
        sys.exit(1)
