"""
Transformations Module
Data cleaning, KPI calculations, pipeline stage mapping, and aggregations.
"""

import pandas as pd
import numpy as np
from datetime import datetime, date


# ============================================
# Pipeline Stage Mapping
# ============================================

# Mapping of raw "Proses Produksi" values to pipeline stages
PROCESS_TO_STAGE = {
    # Ordering (Pre-press / Material Preparation)
    'TIDAK DIKETAHUI': 'Ordering',
    'TNP POT': 'Ordering',
    'BAHAN BAKU': 'Ordering',
    'TNP OOT': 'Ordering',
    'TNPPOT': 'Ordering',
    
    # Cutting (Potong)
    'POT CROSS': 'Cutting',
    'POT JD 4 UK A5': 'Cutting',
    'POT MENTAH': 'Cutting',
    'SISIR KELILING': 'Cutting',
    'POT': 'Cutting',
    'POTONG': 'Cutting',
    
    # Completing (Finishing)
    'PON (KUNCIAN)': 'Completing',
    'COVER : LAM DOFT': 'Completing',
    'STAPLES TENGAH': 'Completing',
    'JILID LEM': 'Completing',
    'UVI 1MK': 'Completing',
    'LAMINASI': 'Completing',
    'COVER': 'Completing',
    'JILID': 'Completing',
    'STAPLES': 'Completing',
    'PON': 'Completing',
    'FINISHING': 'Completing',
    'COMPLETING': 'Completing',
}


def map_pipeline_stage(proses_produksi):
    """
    Map raw 'Proses Produksi' value to pipeline stage category.
    
    Args:
        proses_produksi (str): Raw production process value
    
    Returns:
        str: Pipeline stage ('Ordering', 'Cutting', 'Completing', or 'Unknown')
    """
    if pd.isna(proses_produksi):
        return 'Unknown'
    
    proses_str = str(proses_produksi).strip().upper()
    
    # Check for partial matches if exact match not found
    if proses_str in PROCESS_TO_STAGE:
        return PROCESS_TO_STAGE[proses_str]
    
    # Partial matching for longer strings
    for key, stage in PROCESS_TO_STAGE.items():
        if key in proses_str or proses_str in key:
            return stage
    
    # Default to Completing if contains finishing-related keywords
    finishing_keywords = ['JILID', 'STAPLES', 'PON', 'LAM', 'COVER', 'UVI', 'FINISH']
    for kw in finishing_keywords:
        if kw in proses_str:
            return 'Completing'
    
    # Default to Unknown
    return 'Unknown'


def clean_data(df):
    """
    Clean and preprocess the raw DataFrame from Google Sheets.
    
    Args:
        df (pd.DataFrame): Raw data from Google Sheets
    
    Returns:
        pd.DataFrame: Cleaned and enriched DataFrame
    """
    if df.empty:
        return df
    
    # Create a copy to avoid SettingWithCopyWarning
    df = df.copy()
    
    # Standardize column names (strip whitespace, normalize)
    df.columns = [col.strip() for col in df.columns]
    
    # Handle date columns - try common date formats
    date_columns = ['Tgl SO', 'Estimasi', 'Tgl DO']
    for col in date_columns:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors='coerce', format='mixed')
    
    # Parse numeric columns
    numeric_columns = ['Qty SO', 'Qty DO', 'SO Price']
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
    
    # Add Pipeline_Stage column
    if 'Proses Produksi' in df.columns:
        df['Pipeline_Stage'] = df['Proses Produksi'].apply(map_pipeline_stage)
    
    # Calculate Lead Time (days between Tgl SO and Tgl DO)
    df = calculate_lead_time(df)
    
    # Add overdue flag
    df = calculate_is_overdue(df)
    
    # Add Delivery Gap (actual vs estimated delivery)
    df = calculate_delivery_gap(df)
    
    # Extract month/year for aggregations
    if 'Tgl SO' in df.columns:
        df['Month_SO'] = df['Tgl SO'].dt.to_period('M')
        df['Year'] = df['Tgl SO'].dt.year
        df['Month'] = df['Tgl SO'].dt.month
        df['Month_Name'] = df['Tgl SO'].dt.strftime('%b')
    
    return df


def calculate_lead_time(df):
    """
    Calculate lead time between SO date and DO date.
    
    Args:
        df (pd.DataFrame): DataFrame with 'Tgl SO' and 'Tgl DO' columns
    
    Returns:
        pd.DataFrame: DataFrame with 'Lead_Time_Days' column added
    """
    if 'Tgl SO' in df.columns and 'Tgl DO' in df.columns:
        df['Lead_Time_Days'] = (df['Tgl DO'] - df['Tgl SO']).dt.days
        df['Lead_Time_Days'] = df['Lead_Time_Days'].clip(lower=0)  # No negative lead times
    else:
        df['Lead_Time_Days'] = 0
    
    return df


def calculate_is_overdue(df):
    """
    Determine if an order is overdue based on Estimasi date.
    
    Args:
        df (pd.DataFrame): DataFrame with 'Estimasi' column
    
    Returns:
        pd.DataFrame: DataFrame with 'Is_Overdue' column added
    """
    today = pd.Timestamp.now()
    
    if 'Estimasi' in df.columns:
        df['Is_Overdue'] = (df['Estimasi'] < today) & (df['Tgl DO'].isna() | (df['Tgl DO'] > df['Estimasi']))
    else:
        df['Is_Overdue'] = False
    
    return df


def calculate_delivery_gap(df):
    """
    Calculate the gap between actual delivery and estimated delivery.
    
    Args:
        df (pd.DataFrame): DataFrame with 'Estimasi' and 'Tgl DO' columns
    
    Returns:
        pd.DataFrame: DataFrame with 'Delivery_Gap' column added
    """
    if 'Estimasi' in df.columns and 'Tgl DO' in df.columns:
        df['Delivery_Gap'] = (df['Tgl DO'] - df['Estimasi']).dt.days
        # Positive = late, Negative = early
    else:
        df['Delivery_Gap'] = 0
    
    return df


# ============================================
# KPI Calculations
# ============================================

def calculate_kpi_business(df):
    """
    Calculate Business Overview KPIs.
    
    Args:
        df (pd.DataFrame): Cleaned DataFrame
    
    Returns:
        dict: Dictionary of KPI values
    """
    kpis = {}
    
    # 1. Total Revenue SO
    if 'SO Price' in df.columns:
        kpis['total_revenue'] = df['SO Price'].sum()
    else:
        kpis['total_revenue'] = 0
    
    # 2. Total Orders
    kpis['total_orders'] = len(df)
    
    # 3. Avg Order Value
    kpis['avg_order_value'] = kpis['total_revenue'] / kpis['total_orders'] if kpis['total_orders'] > 0 else 0
    
    # 4. Active Customers
    if 'Nama Pelanggan' in df.columns or 'Customer' in df.columns:
        customer_col = 'Nama Pelanggan' if 'Nama Pelanggan' in df.columns else 'Customer'
        kpis['active_customers'] = df[customer_col].nunique()
    else:
        kpis['active_customers'] = 0
    
    # 5. Revenue Not Yet Invoiced
    if 'Status Faktur' in df.columns and 'SO Price' in df.columns:
        not_invoiced = df[~df['Status Faktur'].str.contains('Done Faktur', na=False, case=False)]
        kpis['revenue_uninvoiced'] = not_invoiced['SO Price'].sum()
    else:
        kpis['revenue_uninvoiced'] = 0
    
    # 6. Order Overdue
    if 'Is_Overdue' in df.columns:
        kpis['order_overdue'] = df['Is_Overdue'].sum()
    else:
        kpis['order_overdue'] = 0
    
    # 7. Avg Lead Time
    if 'Lead_Time_Days' in df.columns:
        kpis['avg_lead_time'] = round(df['Lead_Time_Days'].mean(), 1)
    else:
        kpis['avg_lead_time'] = 0
    
    # 8. Pending Delivery
    if 'Tgl DO' in df.columns:
        kpis['pending_delivery'] = df['Tgl DO'].isna().sum()
    else:
        kpis['pending_delivery'] = 0
    
    return kpis


def calculate_kpi_production(df):
    """
    Calculate Production Monitoring KPIs.
    
    Args:
        df (pd.DataFrame): Cleaned DataFrame
    
    Returns:
        dict: Dictionary of KPI values
    """
    kpis = {}
    
    # 1. Total Active Jobs
    kpis['total_job_aktif'] = len(df)
    
    # 2. Currently in Production
    if 'Pipeline_Stage' in df.columns:
        in_production = df[df['Pipeline_Stage'].isin(['Cutting', 'Completing'])]
        kpis['sedang_produksi'] = len(in_production)
    else:
        kpis['sedang_produksi'] = 0
    
    # 3. Waiting to Print (Antri Cetak)
    if 'Pipeline_Stage' in df.columns:
        antri_cetak = df[df['Pipeline_Stage'] == 'Ordering']
        kpis['antri_cetak'] = len(antri_cetak)
    else:
        kpis['antri_cetak'] = 0
    
    # 4. Completed Today
    today = pd.Timestamp.now().normalize()
    if 'Tgl DO' in df.columns:
        selesai_hari_ini = df[df['Tgl DO'].dt.normalize() == today]
        kpis['selesai_hari_ini'] = len(selesai_hari_ini)
    else:
        kpis['selesai_hari_ini'] = 0
    
    # 5. Total Qty Produced
    if 'Qty SO' in df.columns:
        kpis['total_qty_diproduksi'] = df['Qty SO'].sum()
    else:
        kpis['total_qty_diproduksi'] = 0
    
    # 6. Total Qty Delivered
    if 'Qty DO' in df.columns:
        kpis['total_qty_dikirim'] = df['Qty DO'].sum()
    else:
        kpis['total_qty_dikirim'] = 0
    
    # 7. Late Orders
    if 'Is_Overdue' in df.columns:
        kpis['late_orders'] = df['Is_Overdue'].sum()
    else:
        kpis['late_orders'] = 0
    
    # 8. Completion Rate
    if 'Qty SO' in df.columns and 'Qty DO' in df.columns:
        total_qty_so = df['Qty SO'].sum()
        if total_qty_so > 0:
            kpis['completion_rate'] = round((df['Qty DO'].sum() / total_qty_so) * 100, 1)
        else:
            kpis['completion_rate'] = 0
    else:
        kpis['completion_rate'] = 0
    
    return kpis


def calculate_kpi_finance(df):
    """
    Calculate Finance & Invoice KPIs.
    
    Args:
        df (pd.DataFrame): Cleaned DataFrame
    
    Returns:
        dict: Dictionary of KPI values
    """
    kpis = {}
    
    # Filter for invoiced data
    if 'Status Faktur' in df.columns:
        invoiced = df[df['Status Faktur'].str.contains('Done Faktur', na=False, case=False)]
        not_invoiced = df[~df['Status Faktur'].str.contains('Done Faktur', na=False, case=False)]
    else:
        invoiced = pd.DataFrame()
        not_invoiced = df
    
    # 1. Total Outstanding (belum difaktur)
    if 'SO Price' in df.columns and not not_invoiced.empty:
        kpis['total_outstanding'] = not_invoiced['SO Price'].sum()
    else:
        kpis['total_outstanding'] = 0
    
    # 2. Invoiced This Month
    current_month = pd.Timestamp.now().to_period('M')
    if 'Month_SO' in df.columns and 'SO Price' in df.columns and not invoiced.empty:
        difaktur_bulan_ini = invoiced[invoiced['Month_SO'] == current_month]
        kpis['difaktur_bulan_ini'] = difaktur_bulan_ini['SO Price'].sum()
    else:
        kpis['difaktur_bulan_ini'] = 0
    
    # 3. Avg DSO (Days Sales Outstanding)
    kpis['avg_dso'] = calculate_dso(df)
    
    # 4. % Invoiced
    total_revenue = df['SO Price'].sum() if 'SO Price' in df.columns else 0
    if total_revenue > 0:
        invoiced_revenue = invoiced['SO Price'].sum() if not invoiced.empty and 'SO Price' in invoiced.columns else 0
        kpis['persen_difaktur'] = round((invoiced_revenue / total_revenue) * 100, 1)
    else:
        kpis['persen_difaktur'] = 0
    
    # 5. Pending Invoices
    kpis['pending_invoices'] = len(not_invoiced) if not not_invoiced.empty else 0
    
    # 6. Total Invoiced
    kpis['total_invoiced'] = invoiced['SO Price'].sum() if not invoiced.empty and 'SO Price' in invoiced.columns else 0
    
    # 7. Overdue 60+ Days
    if 'Estimasi' in df.columns:
        overdue_60 = df[df['Estimasi'] < pd.Timestamp.now() - pd.Timedelta(days=60)]
        kpis['overdue_60_days'] = len(overdue_60)
    else:
        kpis['overdue_60_days'] = 0
    
    # 8. Avg Invoice Value
    if not invoiced.empty and 'SO Price' in invoiced.columns:
        kpis['avg_invoice_value'] = invoiced['SO Price'].mean()
    else:
        kpis['avg_invoice_value'] = 0
    
    return kpis


def calculate_dso(df):
    """
    Calculate Days Sales Outstanding.
    
    Args:
        df (pd.DataFrame): Cleaned DataFrame
    
    Returns:
        float: DSO value in days
    """
    if 'Tgl SO' not in df.columns or 'SO Price' not in df.columns:
        return 0
    
    # Simple DSO = (Outstanding AR / Total Revenue) * Number of Days
    total_revenue = df['SO Price'].sum()
    if total_revenue == 0:
        return 0
    
    # Filter outstanding (not yet invoiced)
    if 'Status Faktur' in df.columns:
        outstanding = df[~df['Status Faktur'].str.contains('Done Faktur', na=False, case=False)]
        outstanding_ar = outstanding['SO Price'].sum() if not outstanding.empty else 0
    else:
        outstanding_ar = total_revenue
    
    # Get date range in days
    date_range = (df['Tgl SO'].max() - df['Tgl SO'].min()).days
    if date_range <= 0:
        date_range = 30  # Default to 30 days if no range
    
    dso = (outstanding_ar / total_revenue) * date_range
    return round(dso, 1)


# ============================================
# Aggregation Functions
# ============================================

def calculate_invoice_aging(df):
    """
    Calculate invoice aging buckets.
    
    Args:
        df (pd.DataFrame): Cleaned DataFrame
    
    Returns:
        pd.DataFrame: Aggregated aging data with buckets
    """
    today = pd.Timestamp.now()
    
    if 'Estimasi' not in df.columns or 'Status Faktur' not in df.columns:
        return pd.DataFrame()
    
    # Filter not yet invoiced
    not_invoiced = df[~df['Status Faktur'].str.contains('Done Faktur', na=False, case=False)].copy()
    
    if not_invoiced.empty:
        return pd.DataFrame({'Bucket': ['<30', '31-60', '61-90', '>90'], 'Amount': [0, 0, 0, 0]})
    
    # Calculate age in days from Estimasi
    not_invoiced['Age_Days'] = (today - not_invoiced['Estimasi']).dt.days
    
    # Define buckets
    def age_bucket(days):
        if days <= 30:
            return '<30'
        elif days <= 60:
            return '31-60'
        elif days <= 90:
            return '61-90'
        else:
            return '>90'
    
    not_invoiced['Aging_Bucket'] = not_invoiced['Age_Days'].apply(age_bucket)
    
    # Aggregate
    aging_df = not_invoiced.groupby('Aging_Bucket')['SO Price'].sum().reset_index()
    aging_df.columns = ['Bucket', 'Amount']
    
    # Ensure all buckets exist
    all_buckets = pd.DataFrame({'Bucket': ['<30', '31-60', '61-90', '>90']})
    aging_df = all_buckets.merge(aging_df, on='Bucket', how='left').fillna(0)
    
    return aging_df


def get_top_customers(df, top_n=10):
    """
    Get top N customers by revenue.
    
    Args:
        df (pd.DataFrame): Cleaned DataFrame
        top_n (int): Number of top customers to return
    
    Returns:
        pd.DataFrame: Top customers with revenue
    """
    customer_col = 'Nama Pelanggan' if 'Nama Pelanggan' in df.columns else 'Customer'
    
    if customer_col not in df.columns or 'SO Price' not in df.columns:
        return pd.DataFrame()
    
    top_customers = (
        df.groupby(customer_col)['SO Price']
        .sum()
        .sort_values(ascending=False)
        .head(top_n)
        .reset_index()
    )
    top_customers.columns = ['Customer', 'Revenue']
    
    return top_customers


def get_bottleneck_processes(df, top_n=10):
    """
    Identify bottleneck processes by count of jobs in queue.
    
    Args:
        df (pd.DataFrame): Cleaned DataFrame
        top_n (int): Number of top bottlenecks to return
    
    Returns:
        pd.DataFrame: Top bottleneck processes
    """
    if 'Proses Produksi' not in df.columns:
        return pd.DataFrame()
    
    # Count jobs per process, excluding completed/delivered
    if 'Tgl DO' in df.columns:
        in_progress = df[df['Tgl DO'].isna()]
    else:
        in_progress = df
    
    bottlenecks = (
        in_progress.groupby('Proses Produksi')
        .size()
        .sort_values(ascending=False)
        .head(top_n)
        .reset_index()
    )
    bottlenecks.columns = ['Process', 'Job_Count']
    
    return bottlenecks


def get_revenue_trend(df):
    """
    Calculate revenue trend over time (monthly).
    
    Args:
        df (pd.DataFrame): Cleaned DataFrame
    
    Returns:
        pd.DataFrame: Monthly revenue and order count
    """
    if 'Month_SO' not in df.columns or 'SO Price' not in df.columns:
        return pd.DataFrame()
    
    trend = (
        df.groupby('Month_SO')
        .agg(Revenue=('SO Price', 'sum'), Orders=('No. SO', 'nunique'))
        .reset_index()
        .sort_values('Month_SO')
    )
    trend['Month_Label'] = trend['Month_SO'].astype(str)
    
    return trend


def get_revenue_by_unit(df):
    """
    Calculate revenue per business unit.
    
    Args:
        df (pd.DataFrame): Cleaned DataFrame
    
    Returns:
        pd.DataFrame: Revenue by unit
    """
    unit_col = 'Unit Bisnis' if 'Unit Bisnis' in df.columns else None
    
    if unit_col and 'SO Price' in df.columns:
        by_unit = (
            df.groupby(unit_col)['SO Price']
            .sum()
            .sort_values(ascending=False)
            .reset_index()
        )
        by_unit.columns = ['Unit', 'Revenue']
        return by_unit
    
    return pd.DataFrame()


def get_machine_utilization(df):
    """
    Calculate machine utilization based on job count per machine.
    
    Args:
        df (pd.DataFrame): Cleaned DataFrame
    
    Returns:
        pd.DataFrame: Machine utilization data
    """
    if 'Mesin' not in df.columns:
        return pd.DataFrame()
    
    utilization = (
        df.groupby('Mesin')
        .size()
        .sort_values(ascending=False)
        .reset_index()
    )
    utilization.columns = ['Machine', 'Job_Count']
    
    # Add utilization percentage
    total = utilization['Job_Count'].sum()
    if total > 0:
        utilization['Utilization_Pct'] = round((utilization['Job_Count'] / total) * 100, 1)
    
    return utilization