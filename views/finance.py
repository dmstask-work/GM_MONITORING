"""
Finance & Invoice Tab
KPI cards, visualizations, and data tables for financial tracking.
"""

from dash import html, dcc, dash_table
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from logic.transformations import (
    calculate_kpi_finance,
    calculate_invoice_aging,
)

# Chart color constants (hex — Plotly does not support oklch())
_ACCENT    = '#F43F5E'      # brand rose
_ACCENT_2  = '#FDA4AF'      # lighter rose
_ACCENT_3  = '#BE123C'      # darker rose / crimson
_SUCCESS   = '#6EE7B7'      # mint
_WARNING   = '#FDE047'      # yellow
_DANGER    = '#BE123C'      # crimson
_BORDER    = 'rgba(255,255,255,0.08)'  # subtle grid border
_TEXT_2    = 'rgba(255,255,255,0.7)'   # secondary text


def create_kpi_cards(kpis):
    """Create KPI card components for Finance & Invoice."""
    def fmt_currency(val):
        if val >= 1_000_000_000:
            return f'Rp{val/1_000_000_000:.1f}B'
        elif val >= 1_000_000:
            return f'Rp{val/1_000_000:.1f}M'
        elif val >= 1_000:
            return f'Rp{val/1_000:.0f}K'
        else:
            return f'Rp{val:.0f}'
    
    def fmt_number(val):
        if val >= 1_000_000:
            return f'{val/1_000_000:.1f}M'
        elif val >= 1_000:
            return f'{val/1_000:.1f}K'
        else:
            return f'{val:.0f}'
    
    cards_data = [
        {'label': 'Total Outstanding', 'value': fmt_currency(kpis.get('total_outstanding', 0)), 'color': 'danger'},
        {'label': 'Difaktur Bulan Ini', 'value': fmt_currency(kpis.get('difaktur_bulan_ini', 0)), 'color': 'success'},
        {'label': 'Avg DSO', 'value': f'{kpis.get("avg_dso", 0)} Hari', 'color': 'primary'},
        {'label': '% Difaktur', 'value': f'{kpis.get("persen_difaktur", 0)}%', 'color': 'primary'},
        {'label': 'Pending Invoices', 'value': fmt_number(kpis.get('pending_invoices', 0)), 'color': 'warning'},
        {'label': 'Total Invoiced', 'value': fmt_currency(kpis.get('total_invoiced', 0)), 'color': 'success'},
        {'label': 'Overdue 60+ Days', 'value': fmt_number(kpis.get('overdue_60_days', 0)), 'color': 'danger'},
        {'label': 'Avg Invoice Value', 'value': fmt_currency(kpis.get('avg_invoice_value', 0)), 'color': 'primary'},
    ]
    
    cards = []
    for card in cards_data:
        cards.append(
            html.Div(
                className='kpi-card',
                children=[
                    html.Div(card['label'], className='kpi-label'),
                    html.Div(card['value'], className=f'kpi-value {card["color"]}'),
                ]
            )
        )
    
    return html.Div(className='kpi-grid', children=cards)


def create_invoice_aging_chart(df):
    """Create invoice aging bar chart (outstanding by aging bucket)."""
    aging_data = calculate_invoice_aging(df)
    
    if aging_data.empty:
        return html.Div('No data available', className='chart-container')
    
    colors = {
        '<30': _SUCCESS,
        '31-60': _WARNING,
        '61-90': _ACCENT_2,
        '>90': _DANGER
    }
    
    fig = px.bar(
        aging_data,
        x='Bucket',
        y='Amount',
        title=None,
        color='Bucket',
        color_discrete_map=colors,
        text_auto='.2s',
        category_orders={'Bucket': ['<30', '31-60', '61-90', '>90']}
    )
    
    fig.update_traces(
        texttemplate='Rp%{y:,.0f}',
        hovertemplate='<b>%{x}</b><br>Outstanding: Rp%{y:,.0f}<extra></extra>'
    )
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(
            title='Aging Bucket (Days)',
            showgrid=False
        ),
        yaxis=dict(
            title='Outstanding Amount (Rp)',
            showgrid=True,
            gridcolor=_BORDER
        ),
        showlegend=False,
        margin=dict(l=40, r=40, t=20, b=40),
        font=dict(color=_TEXT_2)
    )
    
    return dcc.Graph(figure=fig, config={'displayModeBar': False})


def create_outstanding_by_customer_chart(df):
    """Create outstanding amount per customer horizontal bar chart."""
    customer_col = 'Nama Pelanggan' if 'Nama Pelanggan' in df.columns else 'Customer'
    
    if customer_col not in df.columns or 'SO Price' not in df.columns:
        return html.Div('No data available', className='chart-container')
    
    if 'Status Faktur' in df.columns:
        outstanding = df[~df['Status Faktur'].str.contains('Done Faktur', na=False, case=False)]
    else:
        outstanding = df
    
    if outstanding.empty:
        return html.Div('No outstanding data', className='chart-container')
    
    outstanding_by_customer = (
        outstanding.groupby(customer_col)['SO Price']
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index()
    )
    outstanding_by_customer.columns = ['Customer', 'Outstanding']
    
    fig = px.bar(
        outstanding_by_customer,
        y='Customer',
        x='Outstanding',
        orientation='h',
        title=None,
        color='Outstanding',
        color_continuous_scale=[_ACCENT_2, _ACCENT, _ACCENT_3],
        text_auto='.2s'
    )
    
    fig.update_traces(
        hovertemplate='<b>%{y}</b><br>Outstanding: Rp%{x:,.0f}<extra></extra>',
        texttemplate='Rp%{x:,.0f}'
    )
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(showgrid=True, gridcolor=_BORDER, title=None),
        yaxis=dict(title=None, autorange='reversed'),
        coloraxis_showscale=False,
        margin=dict(l=20, r=20, t=20, b=20),
        font=dict(color=_TEXT_2)
    )
    
    return dcc.Graph(figure=fig, config={'displayModeBar': False})


def create_invoice_trend_chart(df):
    """Create invoice trend line chart."""
    if 'Month_SO' not in df.columns or 'SO Price' not in df.columns:
        return html.Div('No data available', className='chart-container')
    
    if 'Status Faktur' in df.columns:
        invoiced = df[df['Status Faktur'].str.contains('Done Faktur', na=False, case=False)]
    else:
        invoiced = df
    
    if invoiced.empty:
        return html.Div('No invoice data available', className='chart-container')
    
    monthly_invoice = (
        invoiced.groupby('Month_SO')
        .agg(Total=('SO Price', 'sum'), Count=('No. SO', 'nunique'))
        .reset_index()
        .sort_values('Month_SO')
    )
    monthly_invoice['Month_Label'] = monthly_invoice['Month_SO'].astype(str)
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=monthly_invoice['Month_Label'],
        y=monthly_invoice['Total'],
        name='Total Invoice',
        line=dict(color=_SUCCESS, width=3),
        marker=dict(size=8, color=_SUCCESS),
        fill='tozeroy',
        fillcolor='rgba(110, 231, 183, 0.1)',
        hovertemplate='Rp%{y:,.0f}<extra></extra>'
    ))
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        hovermode='x unified',
        xaxis=dict(showgrid=False, title=None),
        yaxis=dict(
            title='Invoice Amount (Rp)',
            showgrid=True,
            gridcolor=_BORDER
        ),
        margin=dict(l=40, r=40, t=20, b=40),
        font=dict(color=_TEXT_2)
    )
    
    return dcc.Graph(figure=fig, config={'displayModeBar': False})


def create_revenue_realisasi_chart(df):
    """Create revenue realization per month bar chart."""
    if 'Month_SO' not in df.columns or 'SO Price' not in df.columns:
        return html.Div('No data available', className='chart-container')
    
    monthly_data = df.groupby('Month_SO').agg(
        Total_Revenue=('SO Price', 'sum')
    ).reset_index()
    
    if 'Status Faktur' in df.columns:
        invoiced = df[df['Status Faktur'].str.contains('Done Faktur', na=False, case=False)]
        monthly_invoiced = invoiced.groupby('Month_SO').agg(
            Invoiced=('SO Price', 'sum')
        ).reset_index()
        monthly_data = monthly_data.merge(monthly_invoiced, on='Month_SO', how='left').fillna(0)
    else:
        monthly_data['Invoiced'] = monthly_data['Total_Revenue']
    
    monthly_data = monthly_data.sort_values('Month_SO')
    monthly_data['Month_Label'] = monthly_data['Month_SO'].astype(str)
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=monthly_data['Month_Label'],
        y=monthly_data['Total_Revenue'],
        name='Total Revenue',
        marker_color='rgba(244, 63, 94, 0.4)',
        hovertemplate='Rp%{y:,.0f}<extra></extra>'
    ))
    
    fig.add_trace(go.Bar(
        x=monthly_data['Month_Label'],
        y=monthly_data['Invoiced'],
        name='Sudah Difaktur',
        marker_color='rgba(110, 231, 183, 0.7)',
        hovertemplate='Rp%{y:,.0f}<extra></extra>'
    ))
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        barmode='group',
        hovermode='x unified',
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='right',
            x=1
        ),
        xaxis=dict(showgrid=False, title=None),
        yaxis=dict(
            title='Amount (Rp)',
            showgrid=True,
            gridcolor=_BORDER
        ),
        margin=dict(l=40, r=40, t=40, b=40),
        # font=dict(color=_TEXT_2),
        font=dict(color=_ACCENT)
    )
    
    return dcc.Graph(figure=fig, config={'displayModeBar': False})


def create_outstanding_invoice_table(df):
    """Create outstanding invoice list detail table."""
    if 'Status Faktur' in df.columns:
        outstanding = df[~df['Status Faktur'].str.contains('Done Faktur', na=False, case=False)].copy()
    else:
        outstanding = df.copy()
    
    if outstanding.empty:
        return html.Div('No outstanding invoices', className='data-table-container')
    
    display_cols = ['No. SO', 'Nama Pelanggan', 'SO Price', 'Tgl SO', 'Estimasi', 'Status Faktur']
    available_cols = [col for col in display_cols if col in outstanding.columns]
    
    if not available_cols:
        return html.Div('No data available', className='data-table-container')
    
    table_df = outstanding[available_cols].copy()
    
    for col in ['Tgl SO', 'Estimasi']:
        if col in table_df.columns:
            table_df[col] = table_df[col].dt.strftime('%d/%m/%Y')
    
    if 'SO Price' in table_df.columns:
        table_df['SO Price'] = table_df['SO Price'].apply(lambda x: f'Rp{x:,.0f}')
    
    if 'Estimasi' in outstanding.columns:
        today = pd.Timestamp.now()
        aging_days = (today - outstanding['Estimasi']).dt.days
        table_df['Aging (Days)'] = aging_days.apply(lambda x: max(x, 0))
    
    column_names = {
        'No. SO': 'No. SO',
        'Nama Pelanggan': 'Customer',
        'SO Price': 'Amount',
        'Tgl SO': 'Tgl SO',
        'Estimasi': 'Estimasi',
        'Status Faktur': 'Status'
    }
    table_df = table_df.rename(columns=column_names)
    
    return html.Div(
        className='data-table-container',
        children=[
            html.Div('Outstanding Invoice List', className='chart-title'),
            dash_table.DataTable(
                columns=[{'name': col, 'id': col} for col in table_df.columns],
                data=table_df.to_dict('records'),
                page_size=10,
                style_table={'overflowX': 'auto'},
                style_header={
                    'backgroundColor': 'rgba(255, 255, 255, 0.05)',
                    'color': 'rgba(255, 255, 255, 0.7)',
                    'fontWeight': '600',
                    'border': 'none',
                    'textTransform': 'uppercase',
                    'fontSize': '0.75rem',
                    'letterSpacing': '0.5px'
                },
                style_cell={
                    'backgroundColor': 'transparent',
                    'color': 'rgba(255, 255, 255, 0.9)',
                    'border': 'none',
                    'padding': '8px 12px',
                    'fontSize': '0.875rem'
                },
                style_data_conditional=[
                    {
                        'if': {'row_index': 'odd'},
                        'backgroundColor': 'rgba(255, 255, 255, 0.02)'
                    },
                    {
                        'if': {
                            'column_id': 'Aging (Days)',
                            'filter_query': '{Aging (Days)} > 60'
                        },
                        'color': '#FECDD3',
                        'fontWeight': '600'
                    }
                ],
                style_as_list_view=True
            )
        ]
    )


def create_finance_layout(df):
    """Create the complete Finance & Invoice tab layout — Stat-Led macrostructure."""
    kpis = calculate_kpi_finance(df)
    
    layout = html.Div(
        className='tab-content',
        children=[
            html.H1(
                className='tab-header',
                children=[html.Span('Finance'), ' & Invoice']
            ),
            
            create_kpi_cards(kpis),
            
            html.Div(
                className='grid-2',
                children=[
                    html.Div(
                        className='chart-container',
                        children=[
                            html.Div('Invoice Aging — Outstanding', className='chart-title'),
                            create_invoice_aging_chart(df)
                        ]
                    ),
                    html.Div(
                        className='chart-container',
                        children=[
                            html.Div('Outstanding per Pelanggan', className='chart-title'),
                            create_outstanding_by_customer_chart(df)
                        ]
                    ),
                ]
            ),
            
            html.Div(
                className='grid-2',
                children=[
                    html.Div(
                        className='chart-container',
                        children=[
                            html.Div('Tren Invoice Masuk', className='chart-title'),
                            create_invoice_trend_chart(df)
                        ]
                    ),
                    html.Div(
                        className='chart-container',
                        children=[
                            html.Div('Realisasi Revenue per Bulan', className='chart-title'),
                            create_revenue_realisasi_chart(df)
                        ]
                    ),
                ]
            ),
            
            create_outstanding_invoice_table(df),
        ]
    )
    
    return layout