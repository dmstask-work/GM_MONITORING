"""
Data Loader Module
Handles Google Sheets authentication, data fetching, and caching.
"""

import os
import json
from dotenv import load_dotenv
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from flask_caching import Cache

# Load environment variables
load_dotenv()

# Initialize cache
cache = Cache(config={'CACHE_TYPE': 'SimpleCache'})

# Google Sheets API scope
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets.readonly',
    'https://www.googleapis.com/auth/drive.readonly'
]


def get_google_credentials():
    """
    Authenticate and return Google Sheets credentials using service account.
    
    Returns:
        Credentials: Google service account credentials
    """
    service_account_path = os.getenv('GOOGLE_SERVICE_ACCOUNT_JSON', 'service_account.json')
    
    if os.path.exists(service_account_path):
        creds = Credentials.from_service_account_file(
            service_account_path, scopes=SCOPES
        )
    else:
        # Try loading from environment variable (JSON string)
        service_account_json = os.getenv('GOOGLE_SERVICE_ACCOUNT_JSON')
        if service_account_json and service_account_json.startswith('{'):
            creds = Credentials.from_service_account_info(
                json.loads(service_account_json), scopes=SCOPES
            )
        else:
            raise FileNotFoundError(
                f"Service account file not found at {service_account_path}. "
                "Please provide a valid path or set GOOGLE_SERVICE_ACCOUNT_JSON as a JSON string."
            )
    
    return creds


def fetch_data_from_sheets():
    """
    Fetch raw data from Google Sheets and return as a Pandas DataFrame.
    
    Returns:
        pd.DataFrame: Raw data from Google Sheets
    """
    spreadsheet_id = os.getenv('SPREADSHEET_ID')
    sheet_name = os.getenv('SHEET_NAME', 'CLEAND SO V2')
    
    if not spreadsheet_id:
        raise ValueError("SPREADSHEET_ID environment variable is not set.")
    
    # Authenticate
    creds = get_google_credentials()
    client = gspread.authorize(creds)
    
    # Open spreadsheet and worksheet
    spreadsheet = client.open_by_key(spreadsheet_id)
    worksheet = spreadsheet.worksheet(sheet_name)
    
    # Get all values (including header row)
    all_values = worksheet.get_all_values()
    
    if not all_values:
        return pd.DataFrame()
    
    # First row as headers, clean them up
    headers = [h.strip() if h else f'Column_{i}' for i, h in enumerate(all_values[0])]
    
    # Data rows
    data_rows = all_values[1:]
    
    # Convert to DataFrame
    df = pd.DataFrame(data_rows, columns=headers)
    
    return df


@cache.memoize(timeout=300)  # Cache for 5 minutes by default
def get_cached_data():
    """
    Get data from cache or fetch from Google Sheets if cache is empty/expired.
    Cache TTL is configurable via CACHE_TTL environment variable.
    
    Returns:
        pd.DataFrame: Cached or freshly fetched data
    """
    ttl = int(os.getenv('CACHE_TTL', 300))
    cache.config['CACHE_DEFAULT_TIMEOUT'] = ttl
    
    return fetch_data_from_sheets()


def load_data(use_cache=True):
    """
    Main entry point for loading data.
    
    Args:
        use_cache (bool): Whether to use cached data. Defaults to True.
    
    Returns:
        pd.DataFrame: Cleaned or raw data from Google Sheets
    """
    if use_cache:
        return get_cached_data()
    else:
        return fetch_data_from_sheets()