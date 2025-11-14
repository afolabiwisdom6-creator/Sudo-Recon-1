#!/usr/bin/env python3
"""
Example Usage Script for Reconciliation Engine
This script demonstrates how to use the ReconciliationEngine for your specific use case.
"""

from reconciliation_engine import ReconciliationEngine, TransactionType
import os
from datetime import datetime


def main():
    """Main function to run reconciliation examples"""
    
    print("="*60)
    print("TRANSACTION RECONCILIATION SYSTEM")
    print("="*60)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # ===================================================================
    # CONFIGURATION - Update these paths with your actual file locations
    # ===================================================================
    
    # Example for Nov 3-5 reconciliation
    config_nov_3_5 = {
        "client_path": "/content/drive/MyDrive/Reconciliation(3rd-5th)/sudo-wallet-statement--03-11-2025_05-11-2025.csv",
        "sudo_path": "/content/drive/MyDrive/Reconciliation(3rd-5th)/Sudo Transaction(3rd - 5th).csv",
        "output_dir": "/content/drive/MyDrive/Reconciliation(3rd-5th)/results"
    }
    
    # Example for Oct 16-23 reconciliation
    config_oct_16_23 = {
        "client_path": "/content/drive/MyDrive/Reconciliation(16-23rd)/sudo-wallet-statement--16-10-2025_23-10-2025.csv",
        "sudo_path": "/content/drive/MyDrive/Reconciliation(16-23rd)/Sudo Transaction.csv",
        "output_dir": "/content/drive/MyDrive/Reconciliation(16-23rd)/results"
    }
    
    # ===================================================================
    # EXAMPLE 1: Single Transaction Type Reconciliation
    # ===================================================================
    
    print("\n" + "-"*40)
    print("EXAMPLE 1: Card Creation Reconciliation")
    print("-"*40)
    
    try:
        # Initialize engine
        engine = ReconciliationEngine(
            client_path=config_nov_3_5["client_path"],
            sudo_path=config_nov_3_5["sudo_path"]
        )
        
        # Create output directory
        os.makedirs(config_nov_3_5["output_dir"], exist_ok=True)
        
        # Reconcile card creation transactions
        output_path = os.path.join(
            config_nov_3_5["output_dir"],
            "card_creation_reconciliation.csv"
        )
        
        results = engine.reconcile(
            TransactionType.CARD_CREATION,
            output_path=output_path
        )
        
        print(f"\n✅ Card creation reconciliation complete")
        print(f"   Results saved to: {output_path}")
        
    except Exception as e:
        print(f"❌ Error in Example 1: {str(e)}")
    
    # ===================================================================
    # EXAMPLE 2: Batch Reconciliation (All Types)
    # ===================================================================
    
    print("\n" + "-"*40)
    print("EXAMPLE 2: Batch Reconciliation - All Types")
    print("-"*40)
    
    try:
        # Initialize engine for batch processing
        engine = ReconciliationEngine(
            client_path=config_nov_3_5["client_path"],
            sudo_path=config_nov_3_5["sudo_path"]
        )
        
        # Process all transaction types
        all_results = engine.batch_reconcile(
            output_dir=config_nov_3_5["output_dir"]
        )
        
        print(f"\n✅ Batch reconciliation complete")
        print(f"   Results saved to: {config_nov_3_5['output_dir']}")
        
        # Print summary for each type
        for tx_type, results_df in all_results.items():
            matched = len(results_df[results_df['MatchStatus'] == 'MATCHED'])
            total = len(results_df)
            match_rate = (matched / total * 100) if total > 0 else 0
            print(f"   - {tx_type}: {matched}/{total} matched ({match_rate:.1f}%)")
            
    except Exception as e:
        print(f"❌ Error in Example 2: {str(e)}")
    
    # ===================================================================
    # EXAMPLE 3: Find Duplicate Transactions
    # ===================================================================
    
    print("\n" + "-"*40)
    print("EXAMPLE 3: Duplicate Detection")
    print("-"*40)
    
    try:
        # Check for duplicate card withdrawals
        duplicates = engine.find_duplicates(TransactionType.CARD_WITHDRAWAL)
        
        if not duplicates.empty:
            dup_path = os.path.join(
                config_nov_3_5["output_dir"],
                "duplicate_card_withdrawals.csv"
            )
            duplicates.to_csv(dup_path, index=False)
            
            print(f"⚠️  Found {len(duplicates)} potential duplicate groups")
            print(f"   Details saved to: {dup_path}")
            
            # Show top duplicates
            print("\n   Top 3 duplicate groups:")
            for idx, row in duplicates.head(3).iterrows():
                print(f"   - Reference: {row['reference']}, "
                      f"Amount: {row['amount_num']}, "
                      f"Count: {row['num_duplicates']}")
        else:
            print("✅ No duplicates found")
            
    except Exception as e:
        print(f"❌ Error in Example 3: {str(e)}")
    
    # ===================================================================
    # EXAMPLE 4: Crypto Transaction Reconciliation
    # ===================================================================
    
    print("\n" + "-"*40)
    print("EXAMPLE 4: Crypto Deposit Reconciliation")
    print("-"*40)
    
    try:
        # Crypto uses fuzzy matching automatically
        crypto_output = os.path.join(
            config_nov_3_5["output_dir"],
            "crypto_reconciliation.csv"
        )
        
        crypto_results = engine.reconcile(
            TransactionType.CRYPTO_DEPOSIT,
            output_path=crypto_output
        )
        
        print(f"✅ Crypto reconciliation complete")
        print(f"   Used fuzzy matching with time and amount tolerance")
        
    except Exception as e:
        print(f"❌ Error in Example 4: {str(e)}")
    
    # ===================================================================
    # EXAMPLE 5: Generate Summary Report
    # ===================================================================
    
    print("\n" + "-"*40)
    print("EXAMPLE 5: Summary Report Generation")
    print("-"*40)
    
    try:
        # Export comprehensive summary
        summary_path = os.path.join(
            config_nov_3_5["output_dir"],
            "reconciliation_summary.txt"
        )
        
        engine.export_summary_report(summary_path)
        
        # Get unmatched records for investigation
        missing_sudo = engine.get_unmatched_records('sudo')
        missing_client = engine.get_unmatched_records('client')
        
        if not missing_sudo.empty:
            missing_sudo_path = os.path.join(
                config_nov_3_5["output_dir"],
                "investigate_missing_in_sudo.csv"
            )
            missing_sudo.to_csv(missing_sudo_path, index=False)
            print(f"   {len(missing_sudo)} records missing in Sudo")
        
        if not missing_client.empty:
            missing_client_path = os.path.join(
                config_nov_3_5["output_dir"],
                "investigate_missing_in_client.csv"
            )
            missing_client.to_csv(missing_client_path, index=False)
            print(f"   {len(missing_client)} records missing in Client")
            
    except Exception as e:
        print(f"❌ Error in Example 5: {str(e)}")
    
    # ===================================================================
    # EXAMPLE 6: Process Multiple Date Ranges
    # ===================================================================
    
    print("\n" + "-"*40)
    print("EXAMPLE 6: Multiple Date Range Processing")
    print("-"*40)
    
    date_ranges = [
        {
            "name": "Nov 3-5",
            "config": config_nov_3_5
        },
        {
            "name": "Oct 16-23",
            "config": config_oct_16_23
        }
    ]
    
    for date_range in date_ranges:
        print(f"\nProcessing {date_range['name']}...")
        
        try:
            # Check if files exist
            if not os.path.exists(date_range['config']['client_path']):
                print(f"   ⚠️  Client file not found, skipping")
                continue
            
            if not os.path.exists(date_range['config']['sudo_path']):
                print(f"   ⚠️  Sudo file not found, skipping")
                continue
            
            # Initialize engine for this date range
            engine = ReconciliationEngine(
                client_path=date_range['config']['client_path'],
                sudo_path=date_range['config']['sudo_path']
            )
            
            # Run batch reconciliation
            results = engine.batch_reconcile(
                output_dir=date_range['config']['output_dir']
            )
            
            print(f"   ✅ {date_range['name']} processed successfully")
            
        except Exception as e:
            print(f"   ❌ Error processing {date_range['name']}: {str(e)}")
    
    # ===================================================================
    # COMPLETION
    # ===================================================================
    
    print("\n" + "="*60)
    print("RECONCILIATION COMPLETE")
    print(f"Finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)


def quick_reconcile(client_path: str, sudo_path: str, output_dir: str = "./output"):
    """
    Quick reconciliation function for simple use cases.
    
    Args:
        client_path: Path to client CSV
        sudo_path: Path to sudo CSV
        output_dir: Output directory for results
    """
    print(f"\nQuick Reconciliation")
    print(f"Client file: {client_path}")
    print(f"Sudo file: {sudo_path}")
    print(f"Output directory: {output_dir}\n")
    
    # Create engine and process
    engine = ReconciliationEngine(client_path, sudo_path)
    
    # Run all reconciliations
    results = engine.batch_reconcile(output_dir)
    
    # Print quick summary
    print("\nQuick Summary:")
    for tx_type, df in results.items():
        total = len(df)
        matched = len(df[df['MatchStatus'] == 'MATCHED'])
        print(f"  {tx_type}: {matched}/{total} matched ({matched/total*100:.1f}%)")
    
    return results


if __name__ == "__main__":
    # Run the main examples
    main()
    
    # Or use the quick reconcile function
    # quick_reconcile(
    #     client_path="your_client.csv",
    #     sudo_path="your_sudo.csv",
    #     output_dir="./my_results"
    # )