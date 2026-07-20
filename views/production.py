"""
Production Monitoring Tab
KPI cards, visualizations, and data tables for production floor monitoring.
"""

from dash import html, dcc, dash_table
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from logic.transformations import (
    calculate_kpi_production,
    get_bottleneck_processes,
    get_machine_utilization,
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
    """Create KPI card components for Production Monitoring."""
    def fmt_number(val):
        if val >= 1_000_000:
            return f'{val/1_000_000:.1f}M'
        elif val >= 1_000:
            return f'{val/1_000:.1f}K'
        else:
            return f'{val:.0f}'
    
    cards_data = [
        {'label': 'Total Job Aktif', 'value': fmt_number(kpis.get('total_job_aktif', 0)), 'color': 'primary'},
        {'label': 'Sedang Produksi', 'value': fmt_number(kpis.get('sedang_produksi', 0)), 'color': 'warning'},
        {'label': 'Antri Cetak', 'value': fmt_number(kpis.get('antri_cetak', 0)), 'color': 'warning'},
        {'label': 'Selesai Hari Ini', 'value': fmt_number(kpis.get('selesai_hari_ini', 0)), 'color': 'success'},
        {'label': 'Total Qty Diproduksi', 'value': fmt_number(kpis.get('total_qty_diproduksi', 0)), 'color': 'primary'},
        {'label': 'Total Qty Dikirim', 'value': fmt_number(kpis.get('total_qty_dikirim', 0)), 'color': 'success'},
        {'label': 'Late Orders', 'value': fmt_number(kpis.get('late_orders', 0)), 'color': 'danger'},
        {'label': 'Completion Rate', 'value': f'{kpis.get("completion_rate", 0)}%', 'color': 'primary'},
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


def create_machine_utilization_chart(df):
    """Create machine utilization gauge/bar chart."""
    utilization_data = get_machine_utilization(df)
    
    if utilization_data.empty:
        return html.Div('No data available', className='chart-container')
    
    top_machines = utilization_data.head(10)
    
    fig = px.bar(
        top_machines,
        y='Machine',
        x='Utilization_Pct',
        orientation='h',
        title=None,
        color='Utilization_Pct',
        color_continuous_scale=[_SUCCESS, _WARNING, _ACCENT, _ACCENT_3],
        text_auto='.1f',
        range_color=[0, 100]
    )
    
    fig.update_traces(
        texttemplate='%{x:.1f}%',
        hovertemplate='<b>%{y}</b><br>Utilization: %{x:.1f}%<br>Jobs: %{customdata[0]}<extra></extra>',
        customdata=top_machines[['Job_Count']]
    )
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(
            title='Utilization (%)',
            showgrid=True,
            gridcolor=_BORDER,
            range=[0, 100]
        ),
        yaxis=dict(title=None, autorange='reversed'),
        coloraxis_showscale=False,
        margin=dict(l=20, r=20, t=20, b=40),
        font=dict(color=_TEXT_2)
    )
    
    return dcc.Graph(figure=fig, config={'displayModeBar': False})


def create_bottleneck_chart(df):
    """Create bottleneck processes chart (Top 10)."""
    bottleneck_data = get_bottleneck_processes(df, top_n=10)
    
    if bottleneck_data.empty:
        return html.Div('No data available', className='chart-container')
    
    fig = px.bar(
        bottleneck_data,
        y='Process',
        x='Job_Count',
        orientation='h',
        title=None,
        color='Job_Count',
        color_continuous_scale=[_ACCENT_2, _ACCENT, _ACCENT_3],
        text_auto=True
    )
    
    fig.update_traces(
        hovertemplate='<b>%{y}</b><br>Jobs Waiting: %{x}<extra></extra>'
    )
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(showgrid=True, gridcolor=_BORDER, title='Jobs in Queue'),
        yaxis=dict(title=None, autorange='reversed'),
        coloraxis_showscale=False,
        margin=dict(l=20, r=20, t=20, b=40),
        font=dict(color=_TEXT_2)
    )
    
    return dcc.Graph(figure=fig, config={'displayModeBar': False})


def create_daily_production_chart(df):
    """Create daily production volume by type (stacked bar)."""
    if 'Tgl DO' not in df.columns or 'Qty DO' not in df.columns:
        return html.Div('No data available', className='chart-container')
    
    delivered = df[df['Tgl DO'].notna()].copy()
    
    if delivered.empty:
        return html.Div('No delivery data available', className='chart-container')
    
    delivered['Delivery_Date'] = delivered['Tgl DO'].dt.normalize()
    
    if 'Pipeline_Stage' in delivered.columns:
        daily_prod = (
            delivered.groupby(['Delivery_Date', 'Pipeline_Stage'])['Qty DO']
            .sum()
            .reset_index()
        )
    else:
        daily_prod = (
            delivered.groupby('Delivery_Date')['Qty DO']
            .sum()
            .reset_index()
        )
        daily_prod['Pipeline_Stage'] = 'Completed'
    
    daily_prod = daily_prod.sort_values('Delivery_Date').tail(14)
    
    fig = px.bar(
        daily_prod,
        x='Delivery_Date',
        y='Qty DO',
        color='Pipeline_Stage' if 'Pipeline_Stage' in daily_prod.columns else None,
        title=None,
        color_discrete_map={
            'Ordering': _ACCENT_2,
            'Cutting': _ACCENT,
            'Completing': _ACCENT_3,
            'Completed': _SUCCESS
        },
        barmode='stack'
    )
    
    fig.update_traces(
        hovertemplate='%{y:,.0f} units<extra></extra>'
    )
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(
            title=None,
            showgrid=False,
            tickformat='%d %b'
        ),
        yaxis=dict(
            title='Quantity',
            showgrid=True,
            gridcolor=_BORDER
        ),
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='right',
            x=1
        ),
        margin=dict(l=40, r=40, t=40, b=40),
        font=dict(color=_TEXT_2)
    )
    
    return dcc.Graph(figure=fig, config={'displayModeBar': False})


def create_pipeline_quantity_chart(df):
    """Create quantity by pipeline stage bar/funnel chart."""
    if 'Pipeline_Stage' not in df.columns or 'Qty SO' not in df.columns:
        return html.Div('No data available', className='chart-container')
    
    stage_order = ['Ordering', 'Cutting', 'Completing']
    
    pipeline_qty = (
        df[df['Pipeline_Stage'].isin(stage_order)]
        .groupby('Pipeline_Stage')['Qty SO']
        .sum()
        .reset_index()
    )
    
    all_stages = pd.DataFrame({'Pipeline_Stage': stage_order})
    pipeline_qty = all_stages.merge(pipeline_qty, on='Pipeline_Stage', how='left').fillna(0)
    
    fig = go.Figure(go.Funnel(
        y=pipeline_qty['Pipeline_Stage'],
        x=pipeline_qty['Qty SO'],
        textposition='inside',
        textinfo='value+percent previous',
        marker=dict(
            color=[_ACCENT_2, _ACCENT, _ACCENT_3],
            line=dict(width=1, color='rgba(255,255,255,0.1)')
        ),
        connector=dict(line=dict(color='rgba(255,255,255,0.2)', width=1))
    ))
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=20, r=20, t=20, b=20),
        font=dict(color=_TEXT_2)
    )
    
    return dcc.Graph(figure=fig, config={'displayModeBar': False})


def create_production_queue_table(df):
    """Create production queue detail table with priority based on Estimasi."""
    if 'Tgl DO' in df.columns:
        in_progress = df[df['Tgl DO'].isna()].copy()
    else:
        in_progress = df.copy()
    
    display_cols = ['No. SO', 'Proses Produksi', 'Mesin', 'Qty SO', 'Estimasi', 'Pipeline_Stage']
    available_cols = [col for col in display_cols if col in in_progress.columns]
    
    if not available_cols:
        return html.Div('No data available', className='data-table-container')
    
    table_df = in_progress[available_cols].copy()
    
    if 'Estimasi' in table_df.columns:
        table_df = table_df.sort_values('Estimasi')
        table_df['Estimasi'] = table_df['Estimasi'].dt.strftime('%d/%m/%Y')
    
    if 'Qty SO' in table_df.columns:
        table_df['Qty SO'] = table_df['Qty SO'].apply(lambda x: f'{x:,.0f}')
    
    column_names = {
        'No. SO': 'No. SO',
        'Proses Produksi': 'Process',
        'Mesin': 'Machine',
        'Qty SO': 'Quantity',
        'Estimasi': 'Estimasi Selesai',
        'Pipeline_Stage': 'Stage'
    }
    table_df = table_df.rename(columns=column_names)
    
    return html.Div(
        className='data-table-container',
        children=[
            html.Div('Production Queue (by Priority)', className='chart-title'),
            dash_table.DataTable(
                columns=[{'name': col, 'id': col} for col in table_df.columns],
                data=table_df.to_dict('records'),
                page_size=15,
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
                            'column_id': 'Stage',
                            'filter_query': '{Stage} eq "Completing"'
                        },
                        'backgroundColor': 'rgba(190, 18, 60, 0.1)',
                        'color': '#FECDD3'
                    },
                    {
                        'if': {
                            'column_id': 'Stage',
                            'filter_query': '{Stage} eq "Cutting"'
                        },
                        'backgroundColor': 'rgba(244, 63, 94, 0.1)',
                        'color': '#FDA4AF'
                    },
                    {
                        'if': {
                            'column_id': 'Stage',
                            'filter_query': '{Stage} eq "Ordering"'
                        },
                        'backgroundColor': 'rgba(253, 224, 71, 0.1)',
                        'color': '#FDE047'
                    }
                ],
                style_as_list_view=True
            )
        ]
    )


def create_production_layout(df):
    """Create the complete Production Monitoring tab layout — Stat-Led macrostructure."""
    kpis = calculate_kpi_production(df)
    
    layout = html.Div(
        className='tab-content',
        children=[
            html.H1(
                className='tab-header',
                children=[html.Span('Production'), ' Monitoring']
            ),
            
            create_kpi_cards(kpis),
            
            html.Div(
                className='grid-2',
                children=[
                    html.Div(
                        className='chart-container',
                        children=[
                            html.Div('Utilisasi Mesin', className='chart-title'),
                            create_machine_utilization_chart(df)
                        ]
                    ),
                    html.Div(
                        className='chart-container',
                        children=[
                            html.Div('Bottleneck Proses - Top 10', className='chart-title'),
                            create_bottleneck_chart(df)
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
                            html.Div('Volume Produksi Harian', className='chart-title'),
                            create_daily_production_chart(df)
                        ]
                    ),
                    html.Div(
                        className='chart-container',
                        children=[
                            html.Div('Quantity by Pipeline Stage', className='chart-title'),
                            create_pipeline_quantity_chart(df)
                        ]
                    ),
                ]
            ),
            
            create_production_queue_table(df),
        ]
    )
    
    return layout