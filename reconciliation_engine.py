"""
Transaction Reconciliation Engine
A comprehensive tool for reconciling transactions between different payment systems.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict, List
from enum import Enum


class TransactionType(Enum):
    """Enumeration for transaction types"""
    CARD_CREATION = "card creation"
    CARD_FUNDING = "card funding"
    CARD_WITHDRAWAL = "card withdrawal"
    CRYPTO_DEPOSIT = "crypto deposit"
    ALL = "all"


class ReconciliationEngine:
    """
    Main engine for reconciling transactions between client and sudo systems.
    
    Attributes:
        client_df (pd.DataFrame): Client transaction data
        sudo_df (pd.DataFrame): Sudo transaction data
        matches (pd.DataFrame): Reconciliation results
    """
    
    def __init__(self, client_path: str = None, sudo_path: str = None):
        """
        Initialize the ReconciliationEngine.
        
        Args:
            client_path: Path to client CSV file
            sudo_path: Path to sudo CSV file
        """
        self.client_df = None
        self.sudo_df = None
        self.matches = None
        self.reconciliation_summary = {}
        
        if client_path and sudo_path:
            self.load_data(client_path, sudo_path)
    
    def load_data(self, client_path: str, sudo_path: str) -> None:
        """
        Load data from CSV files.
        
        Args:
            client_path: Path to client CSV file
            sudo_path: Path to sudo CSV file
        """
        try:
            self.client_df = pd.read_csv(client_path)
            self.sudo_df = pd.read_csv(sudo_path)
            
            print(f"✅ Data loaded successfully")
            print(f"Client rows: {len(self.client_df)}, Sudo rows: {len(self.sudo_df)}")
            print(f"Client columns: {self.client_df.columns.tolist()}")
            print(f"Sudo columns: {self.sudo_df.columns.tolist()}")
            
        except Exception as e:
            print(f"❌ Error loading data: {str(e)}")
            raise
    
    def normalize_category(self, df: pd.DataFrame, column: str = 'category') -> pd.DataFrame:
        """
        Normalize category column for consistent filtering.
        
        Args:
            df: DataFrame to normalize
            column: Name of the category column
            
        Returns:
            DataFrame with normalized category column
        """
        if column in df.columns:
            df['category_normalized'] = (
                df[column]
                .astype(str)
                .str.lower()
                .str.replace(r'[\s_\-]+', ' ', regex=True)
                .str.strip()
            )
        return df
    
    def filter_by_category(self, transaction_type: TransactionType) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Filter transactions by category type.
        
        Args:
            transaction_type: Type of transaction to filter
            
        Returns:
            Tuple of (filtered_client_df, filtered_sudo_df)
        """
        client = self.client_df.copy()
        sudo = self.sudo_df.copy()
        
        # Normalize categories
        client = self.normalize_category(client)
        
        if transaction_type == TransactionType.ALL:
            return client, sudo
        
        # Filter client data by transaction type
        if transaction_type == TransactionType.CRYPTO_DEPOSIT:
            # Special handling for crypto deposits
            client = client[
                client['category_normalized'].str.replace(' ', '').str.contains('cryptodeposit', na=False)
            ]
            
            # Filter sudo for crypto credits
            if 'Narration' in sudo.columns:
                sudo['narration_normalized'] = (
                    sudo['Narration']
                    .astype(str)
                    .str.lower()
                    .str.replace(r'[\s_\-]+', '', regex=True)
                )
                sudo = sudo[
                    sudo['narration_normalized'].str.contains('sudoaccountcredit', na=False)
                ]
        else:
            # Standard category filtering
            client = client[
                client['category_normalized'].str.contains(transaction_type.value, na=False)
            ]
        
        print(f"Filtered {transaction_type.value}: Client={len(client)}, Sudo={len(sudo)}")
        return client, sudo
    
    def prepare_columns(self, client_df: pd.DataFrame, sudo_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Select and prepare relevant columns from both datasets.
        
        Args:
            client_df: Client DataFrame
            sudo_df: Sudo DataFrame
            
        Returns:
            Tuple of prepared DataFrames
        """
        # Define column mappings
        sudo_cols = [
            'PaymentReference', 'Amount', 'CreatedAt', 'Type',
            'ProviderReference', 'Business', 'TransactionReference'
        ]
        client_cols = [
            'reference', 'amount', 'serviceReference', 'createdAt',
            'category', 'type', 'status'
        ]
        
        # Select available columns
        sudo_cols = [col for col in sudo_cols if col in sudo_df.columns]
        client_cols = [col for col in client_cols if col in client_df.columns]
        
        sudo_prepared = sudo_df[sudo_cols].copy()
        client_prepared = client_df[client_cols].copy()
        
        # Normalize text fields
        if 'ProviderReference' in sudo_prepared.columns:
            sudo_prepared['ProviderReference'] = (
                sudo_prepared['ProviderReference']
                .astype(str)
                .str.strip()
                .str.lower()
            )
        
        if 'serviceReference' in client_prepared.columns:
            client_prepared['serviceReference'] = (
                client_prepared['serviceReference']
                .astype(str)
                .str.strip()
                .str.lower()
            )
        
        return sudo_prepared, client_prepared
    
    def parse_timestamps(self, sudo_df: pd.DataFrame, client_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Parse and normalize timestamps to WAT (UTC+1).
        
        Args:
            sudo_df: Sudo DataFrame
            client_df: Client DataFrame
            
        Returns:
            Tuple of DataFrames with parsed timestamps
        """
        # Parse Sudo timestamps
        if 'CreatedAt' in sudo_df.columns:
            sudo_df['CreatedAt_parsed'] = pd.to_datetime(
                sudo_df['CreatedAt'].astype(str).str.strip(),
                format='%d %B, %Y, %I:%M %p',
                errors='coerce'
            )
            # Convert to WAT (UTC+1)
            sudo_df['CreatedAt_wat'] = sudo_df['CreatedAt_parsed'] + pd.Timedelta(hours=1)
        
        # Parse Client timestamps
        if 'createdAt' in client_df.columns:
            client_df['createdAt_parsed'] = pd.to_datetime(
                client_df['createdAt'],
                errors='coerce',
                infer_datetime_format=True
            )
        
        return sudo_df, client_df
    
    def exact_match(self, sudo_df: pd.DataFrame, client_df: pd.DataFrame) -> pd.DataFrame:
        """
        Perform exact matching on ProviderReference and serviceReference.
        
        Args:
            sudo_df: Sudo DataFrame
            client_df: Client DataFrame
            
        Returns:
            Matched DataFrame
        """
        matches = pd.merge(
            sudo_df,
            client_df,
            how='right',  # Keep all client rows
            left_on='ProviderReference',
            right_on='serviceReference',
            suffixes=('_sudo', '_client')
        )
        
        # Add match status
        matches['MatchStatus'] = matches['ProviderReference'].apply(
            lambda x: 'MATCHED' if pd.notna(x) and str(x).strip() != '' else 'MISSING_IN_SUDO'
        )
        
        return matches
    
    def fuzzy_match_crypto(self, client_crypto: pd.DataFrame, sudo_crypto: pd.DataFrame,
                          time_tolerance: timedelta = timedelta(hours=2),
                          amount_tolerance: float = 0.20) -> pd.DataFrame:
        """
        Perform fuzzy matching for crypto transactions using time and amount tolerance.
        
        Args:
            client_crypto: Client crypto transactions
            sudo_crypto: Sudo crypto transactions
            time_tolerance: Time window for matching
            amount_tolerance: Percentage tolerance for amount matching
            
        Returns:
            DataFrame with fuzzy matched results
        """
        # Ensure timestamps and amounts are properly parsed
        client_crypto['createdAt_parsed'] = pd.to_datetime(client_crypto['createdAt'], errors='coerce')
        sudo_crypto['CreatedAt_aligned'] = pd.to_datetime(sudo_crypto['CreatedAt'], errors='coerce')
        
        client_crypto['amount'] = pd.to_numeric(client_crypto['amount'], errors='coerce')
        sudo_crypto['Amount'] = pd.to_numeric(sudo_crypto['Amount'], errors='coerce')
        
        matches = []
        used_sudo_refs = set()
        absolute_tolerance = 1.0  # ₦1 difference
        
        for _, c_row in client_crypto.iterrows():
            c_time = c_row['createdAt_parsed']
            c_amt = c_row['amount']
            c_ref = c_row.get('reference', None)
            
            # Skip if already has a match
            if c_ref in [m.get('ClientReference') for m in matches]:
                continue
            
            # Filter sudo transactions within time window
            nearby_sudo = sudo_crypto[
                sudo_crypto['CreatedAt_aligned'].between(
                    c_time - time_tolerance,
                    c_time + time_tolerance
                )
            ].copy()
            
            # Exclude already matched
            nearby_sudo = nearby_sudo[
                ~nearby_sudo['PaymentReference'].isin(used_sudo_refs)
            ]
            
            if nearby_sudo.empty:
                matches.append({
                    'ClientReference': c_ref,
                    'ClientAmount': c_amt,
                    'ClientTime': c_time,
                    'MatchStatus': 'MISSING_IN_SUDO'
                })
                continue
            
            # Check amount closeness
            nearby_sudo['amount_diff'] = abs(nearby_sudo['Amount'] - c_amt)
            possible_matches = nearby_sudo[
                np.isclose(nearby_sudo['Amount'], c_amt, 
                          rtol=amount_tolerance, atol=absolute_tolerance)
            ]
            
            if not possible_matches.empty:
                # Pick best match
                possible_matches['time_diff'] = abs(
                    (possible_matches['CreatedAt_aligned'] - c_time).dt.total_seconds()
                )
                best_match = possible_matches.sort_values(['amount_diff', 'time_diff']).iloc[0]
                
                used_sudo_refs.add(best_match['PaymentReference'])
                
                matches.append({
                    'ClientReference': c_ref,
                    'ClientAmount': c_amt,
                    'ClientTime': c_time,
                    'SudoReference': best_match.get('PaymentReference', None),
                    'SudoAmount': best_match['Amount'],
                    'SudoTime': best_match['CreatedAt_aligned'],
                    'TimeDifference(min)': round(best_match['time_diff'] / 60, 2),
                    'AmountDifference': round(best_match['amount_diff'], 2),
                    'MatchStatus': 'MATCHED'
                })
            else:
                matches.append({
                    'ClientReference': c_ref,
                    'ClientAmount': c_amt,
                    'ClientTime': c_time,
                    'MatchStatus': 'MISSING_IN_SUDO'
                })
        
        return pd.DataFrame(matches)
    
    def find_duplicates(self, transaction_type: TransactionType) -> pd.DataFrame:
        """
        Find potential duplicate transactions.
        
        Args:
            transaction_type: Type of transaction to check for duplicates
            
        Returns:
            DataFrame with duplicate analysis
        """
        client = self.client_df.copy()
        client = self.normalize_category(client)
        
        # Filter by transaction type
        if transaction_type != TransactionType.ALL:
            client = client[
                client['category_normalized'].str.contains(transaction_type.value, na=False)
            ]
        
        # Parse timestamps and amounts
        client['createdAt_parsed'] = pd.to_datetime(client['createdAt'], errors='coerce')
        client['amount_num'] = pd.to_numeric(client['amount'], errors='coerce')
        
        # Group by reference + amount to spot duplicates
        client['dup_count'] = client.groupby(
            ['reference', 'amount_num']
        )['createdAt_parsed'].transform('count')
        
        # Keep only duplicates
        duplicates = client[client['dup_count'] > 1].copy()
        
        # Calculate time differences
        duplicates.sort_values(by=['reference', 'createdAt_parsed'], inplace=True)
        duplicates['time_diff_min'] = (
            duplicates.groupby('reference')['createdAt_parsed']
            .diff()
            .dt.total_seconds() / 60
        )
        
        # Flag likely duplicates
        duplicates['duplicate_flag'] = duplicates['time_diff_min'].apply(
            lambda x: 'LIKELY_DUPLICATE' if pd.notna(x) and x <= 10 else 'POSSIBLE_DUPLICATE'
        )
        
        # Summarize
        summary = (
            duplicates.groupby(['reference', 'amount_num'])
            .agg(
                num_duplicates=('dup_count', 'max'),
                first_time=('createdAt_parsed', 'min'),
                last_time=('createdAt_parsed', 'max'),
                min_time_diff_min=('time_diff_min', 'min')
            )
            .reset_index()
            .sort_values(by='num_duplicates', ascending=False)
        )
        
        return summary
    
    def reconcile(self, transaction_type: TransactionType = TransactionType.ALL,
                 output_path: Optional[str] = None) -> pd.DataFrame:
        """
        Main reconciliation method.
        
        Args:
            transaction_type: Type of transactions to reconcile
            output_path: Optional path to save the results
            
        Returns:
            DataFrame with reconciliation results
        """
        print(f"\n{'='*60}")
        print(f"Starting reconciliation for: {transaction_type.value.upper()}")
        print(f"{'='*60}")
        
        # Filter data by transaction type
        client_filtered, sudo_filtered = self.filter_by_category(transaction_type)
        
        # Prepare columns
        sudo_prepared, client_prepared = self.prepare_columns(sudo_filtered, client_filtered)
        
        # Parse timestamps
        sudo_prepared, client_prepared = self.parse_timestamps(sudo_prepared, client_prepared)
        
        # Perform matching based on transaction type
        if transaction_type == TransactionType.CRYPTO_DEPOSIT:
            # Use fuzzy matching for crypto
            self.matches = self.fuzzy_match_crypto(client_filtered, sudo_filtered)
        else:
            # Use exact matching for others
            self.matches = self.exact_match(sudo_prepared, client_prepared)
        
        # Generate summary
        self.reconciliation_summary = {
            'transaction_type': transaction_type.value,
            'total_records': len(self.matches),
            'match_summary': self.matches['MatchStatus'].value_counts().to_dict()
        }
        
        # Save results if path provided
        if output_path:
            self.save_results(output_path)
        
        self.print_summary()
        
        return self.matches
    
    def batch_reconcile(self, output_dir: str = "./reconciliation_results") -> Dict[str, pd.DataFrame]:
        """
        Reconcile all transaction types at once.
        
        Args:
            output_dir: Directory to save all reconciliation results
            
        Returns:
            Dictionary of reconciliation results by type
        """
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        results = {}
        
        for tx_type in [TransactionType.CARD_CREATION, TransactionType.CARD_FUNDING,
                       TransactionType.CARD_WITHDRAWAL, TransactionType.CRYPTO_DEPOSIT]:
            
            output_path = os.path.join(
                output_dir, 
                f"reconciliation_{tx_type.value.replace(' ', '_')}.csv"
            )
            
            results[tx_type.value] = self.reconcile(tx_type, output_path)
            
            # Also check for duplicates
            dup_path = os.path.join(
                output_dir,
                f"duplicates_{tx_type.value.replace(' ', '_')}.csv"
            )
            duplicates = self.find_duplicates(tx_type)
            if not duplicates.empty:
                duplicates.to_csv(dup_path, index=False)
                print(f"⚠️  Found {len(duplicates)} potential duplicates for {tx_type.value}")
        
        return results
    
    def save_results(self, output_path: str) -> None:
        """
        Save reconciliation results to CSV.
        
        Args:
            output_path: Path to save the CSV file
        """
        if self.matches is not None:
            self.matches.to_csv(output_path, index=False)
            print(f"✅ Results saved to: {output_path}")
        else:
            print("❌ No reconciliation results to save")
    
    def print_summary(self) -> None:
        """Print a summary of the reconciliation results."""
        if self.reconciliation_summary:
            print("\n📊 RECONCILIATION SUMMARY")
            print("-" * 40)
            print(f"Transaction Type: {self.reconciliation_summary['transaction_type']}")
            print(f"Total Records: {self.reconciliation_summary['total_records']}")
            print("\nMatch Status Breakdown:")
            for status, count in self.reconciliation_summary['match_summary'].items():
                percentage = (count / self.reconciliation_summary['total_records']) * 100
                print(f"  {status}: {count} ({percentage:.1f}%)")
            print("-" * 40)
    
    def get_unmatched_records(self, source: str = 'sudo') -> pd.DataFrame:
        """
        Get unmatched records from either sudo or client side.
        
        Args:
            source: 'sudo' or 'client' to specify which unmatched records to return
            
        Returns:
            DataFrame of unmatched records
        """
        if self.matches is None:
            print("❌ No reconciliation performed yet")
            return pd.DataFrame()
        
        if source == 'sudo':
            return self.matches[self.matches['MatchStatus'] == 'MISSING_IN_SUDO']
        elif source == 'client':
            return self.matches[self.matches['MatchStatus'] == 'MISSING_IN_CLIENT']
        else:
            raise ValueError("Source must be 'sudo' or 'client'")
    
    def export_summary_report(self, report_path: str) -> None:
        """
        Export a comprehensive summary report.
        
        Args:
            report_path: Path to save the summary report
        """
        if self.matches is None:
            print("❌ No reconciliation performed yet")
            return
        
        with open(report_path, 'w') as f:
            f.write("TRANSACTION RECONCILIATION REPORT\n")
            f.write("="*60 + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            if self.reconciliation_summary:
                f.write(f"Transaction Type: {self.reconciliation_summary['transaction_type']}\n")
                f.write(f"Total Records: {self.reconciliation_summary['total_records']}\n\n")
                
                f.write("Match Status Summary:\n")
                f.write("-"*40 + "\n")
                for status, count in self.reconciliation_summary['match_summary'].items():
                    percentage = (count / self.reconciliation_summary['total_records']) * 100
                    f.write(f"{status:20} : {count:6} ({percentage:5.1f}%)\n")
            
            f.write("\n" + "="*60 + "\n")
        
        print(f"✅ Summary report saved to: {report_path}")


def main():
    """Example usage of the ReconciliationEngine"""
    
    # Initialize the engine
    engine = ReconciliationEngine(
        client_path="path/to/client.csv",
        sudo_path="path/to/sudo.csv"
    )
    
    # Reconcile specific transaction type
    card_creation_results = engine.reconcile(
        TransactionType.CARD_CREATION,
        output_path="reconciliation_card_creation.csv"
    )
    
    # Or reconcile all types at once
    all_results = engine.batch_reconcile(output_dir="./reconciliation_output")
    
    # Check for duplicates
    duplicates = engine.find_duplicates(TransactionType.CARD_WITHDRAWAL)
    
    # Get unmatched records
    missing_in_sudo = engine.get_unmatched_records('sudo')
    
    # Export summary report
    engine.export_summary_report("reconciliation_summary.txt")


if __name__ == "__main__":
    main()
