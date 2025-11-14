# Transaction Reconciliation Engine

A powerful Python-based reconciliation system for matching and analyzing transactions between multiple payment platforms. This tool automates the process of identifying matched, unmatched, and duplicate transactions across different payment systems.

## 📋 Table of Contents

- [Features](#features)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage Examples](#usage-examples)
- [API Reference](#api-reference)
- [Data Requirements](#data-requirements)
- [Output Files](#output-files)
- [Troubleshooting](#troubleshooting)

## ✨ Features

- **Multi-Type Transaction Support**: Handles card creation, card funding, card withdrawal, and crypto deposits
- **Smart Matching Algorithms**: 
  - Exact matching on reference numbers
  - Fuzzy matching with time and amount tolerance
  - Multi-pass progressive matching
- **Duplicate Detection**: Identifies potential duplicate transactions
- **Timezone Handling**: Automatic timezone conversion (WAT/UTC+1)
- **Comprehensive Reporting**: Detailed summaries and match statistics
- **Batch Processing**: Process multiple transaction types in one run
- **Export Capabilities**: CSV exports with detailed reconciliation results

## 🔧 Installation

### Prerequisites

```bash
# Python 3.7 or higher required
python --version

# Install required packages
pip install pandas numpy
```

### Setup

1. Clone or download the reconciliation engine:

```bash
# Create a project directory
mkdir transaction_reconciliation
cd transaction_reconciliation

# Save the reconciliation_engine.py file
# Copy the provided reconciliation_engine.py to this directory
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `requirements.txt` file:
```
pandas>=1.3.0
numpy>=1.21.0
```

## 🚀 Quick Start

```python
from reconciliation_engine import ReconciliationEngine, TransactionType

# Initialize the engine with your data files
engine = ReconciliationEngine(
    client_path="sudo-wallet-statement.csv",
    sudo_path="Sudo-Transaction.csv"
)

# Reconcile card creation transactions
results = engine.reconcile(
    TransactionType.CARD_CREATION,
    output_path="card_creation_reconciliation.csv"
)

# View summary
engine.print_summary()
```

## 📖 Usage Examples

### Example 1: Basic Reconciliation

```python
from reconciliation_engine import ReconciliationEngine, TransactionType

# Load data
engine = ReconciliationEngine()
engine.load_data(
    client_path="data/client_transactions.csv",
    sudo_path="data/sudo_transactions.csv"
)

# Reconcile card funding transactions
results = engine.reconcile(TransactionType.CARD_FUNDING)

# Check the results
print(f"Total matched: {len(results[results['MatchStatus'] == 'MATCHED'])}")
print(f"Missing in Sudo: {len(results[results['MatchStatus'] == 'MISSING_IN_SUDO'])}")
```

### Example 2: Batch Processing All Transaction Types

```python
# Process all transaction types at once
all_results = engine.batch_reconcile(output_dir="./reconciliation_output")

# Access specific results
card_creation = all_results['card creation']
card_funding = all_results['card funding']
card_withdrawal = all_results['card withdrawal']
crypto_deposit = all_results['crypto deposit']
```

### Example 3: Finding Duplicate Transactions

```python
# Check for duplicate card withdrawals
duplicates = engine.find_duplicates(TransactionType.CARD_WITHDRAWAL)

if not duplicates.empty:
    print(f"Found {len(duplicates)} potential duplicate groups")
    print("\nTop 5 duplicate groups:")
    print(duplicates.head())
    
    # Save duplicates for review
    duplicates.to_csv("duplicate_withdrawals.csv", index=False)
```

### Example 4: Crypto Transaction Reconciliation with Fuzzy Matching

```python
from datetime import timedelta

# Reconcile crypto deposits with custom tolerance
engine = ReconciliationEngine(
    client_path="crypto_client.csv",
    sudo_path="crypto_sudo.csv"
)

# The crypto reconciliation automatically uses fuzzy matching
results = engine.reconcile(
    TransactionType.CRYPTO_DEPOSIT,
    output_path="crypto_reconciliation.csv"
)

# Get unmatched crypto transactions
unmatched = engine.get_unmatched_records('sudo')
print(f"Unmatched crypto transactions: {len(unmatched)}")
```

### Example 5: Generate Comprehensive Reports

```python
# Run full reconciliation
engine.batch_reconcile(output_dir="./reports")

# Export detailed summary report
engine.export_summary_report("reconciliation_summary.txt")

# Get specific unmatched records
missing_in_sudo = engine.get_unmatched_records('sudo')
missing_in_client = engine.get_unmatched_records('client')

# Save unmatched for investigation
missing_in_sudo.to_csv("investigate_missing_sudo.csv", index=False)
missing_in_client.to_csv("investigate_missing_client.csv", index=False)
```

## 📊 Data Requirements

### Client CSV Format (Sudo Wallet Statement)

Required columns:
- `reference`: Transaction reference number
- `amount`: Transaction amount
- `serviceReference`: Service provider reference
- `createdAt`: Transaction timestamp
- `category`: Transaction category (e.g., "Card Creation", "Card_Funding")
- `type`: Transaction type
- `status`: Transaction status

### Sudo CSV Format (Sudo Transactions)

Required columns:
- `PaymentReference`: Payment reference number
- `Amount`: Transaction amount
- `ProviderReference`: Provider reference (matches with client's serviceReference)
- `CreatedAt`: Transaction timestamp (format: "DD Month, YYYY, HH:MM AM/PM")
- `Type`: Transaction type
- `Business`: Business identifier
- `TransactionReference`: Internal transaction reference

### Special Requirements for Crypto Transactions

- Client: `category` should contain "crypto deposit"
- Sudo: `Narration` column should contain "sudo account credit"

## 📁 Output Files

The engine generates several output files:

### Reconciliation Results
- `reconciliation_card_creation.csv`: Card creation matching results
- `reconciliation_card_funding.csv`: Card funding matching results
- `reconciliation_card_withdrawal.csv`: Card withdrawal matching results
- `reconciliation_crypto_deposit.csv`: Crypto deposit matching results

### Duplicate Analysis
- `duplicates_card_withdrawal.csv`: Potential duplicate withdrawals
- `duplicates_[transaction_type].csv`: Duplicates for each type

### Summary Reports
- `reconciliation_summary.txt`: Comprehensive text summary
- Match statistics and percentages

### Output Columns
Each reconciliation output includes:
- Original columns from both datasets (with _sudo and _client suffixes)
- `MatchStatus`: MATCHED, MISSING_IN_SUDO, MISSING_IN_CLIENT, POSSIBLE_MATCH
- `TimeDifference(min)`: Time difference for fuzzy matches
- `AmountDifference`: Amount difference for fuzzy matches

## 🔍 API Reference

### Main Classes

#### ReconciliationEngine

The main engine class for performing reconciliation.

**Methods:**

- `load_data(client_path, sudo_path)`: Load CSV data files
- `reconcile(transaction_type, output_path)`: Perform reconciliation
- `batch_reconcile(output_dir)`: Reconcile all transaction types
- `find_duplicates(transaction_type)`: Find potential duplicates
- `get_unmatched_records(source)`: Get unmatched records
- `export_summary_report(report_path)`: Export summary report
- `print_summary()`: Print reconciliation summary

#### TransactionType (Enum)

Available transaction types:
- `CARD_CREATION`
- `CARD_FUNDING`
- `CARD_WITHDRAWAL`
- `CRYPTO_DEPOSIT`
- `ALL`

## 🐛 Troubleshooting

### Common Issues and Solutions

#### 1. File Not Found Error
```python
# Ensure paths are correct
import os
print(os.path.exists("your_file.csv"))  # Should return True
```

#### 2. Column Not Found
```python
# Check available columns
engine = ReconciliationEngine()
engine.load_data("client.csv", "sudo.csv")
print("Client columns:", engine.client_df.columns.tolist())
print("Sudo columns:", engine.sudo_df.columns.tolist())
```

#### 3. Date Parsing Issues
```python
# The engine handles multiple date formats automatically
# If issues persist, check your date format:
import pandas as pd
df = pd.read_csv("your_file.csv")
print(df['createdAt'].head())  # Check format
```

#### 4. Memory Issues with Large Files
```python
# Process in chunks
chunk_size = 10000
for chunk in pd.read_csv("large_file.csv", chunksize=chunk_size):
    # Process chunk
    pass
```

#### 5. No Matches Found
- Check if reference columns are properly formatted
- Verify category names match expected values
- Ensure timestamps are in the correct timezone

## 📝 Advanced Configuration

### Custom Matching Tolerances

Modify the fuzzy matching parameters in the source code:

```python
# In reconciliation_engine.py, modify these values:
time_tolerance = timedelta(hours=2)  # Adjust time window
amount_tolerance = 0.20  # 20% amount tolerance
absolute_tolerance = 1.0  # ₦1 absolute difference
```

### Adding New Transaction Types

Extend the `TransactionType` enum and update filtering logic:

```python
class TransactionType(Enum):
    # ... existing types ...
    NEW_TYPE = "new type"
    
# Update filter_by_category method to handle new type
```

## 🤝 Contributing

To contribute or report issues:

1. Test with sample data first
2. Document any new features
3. Include example usage
4. Update this README if needed

## 📄 License

This project is provided as-is for transaction reconciliation purposes.

## 📞 Support

For questions or issues:
1. Check the Troubleshooting section
2. Review example usage
3. Ensure data format compliance
4. Test with a small data subset first

---

**Version**: 1.0.0  
**Last Updated**: November 2025  
**Python Compatibility**: 3.7+