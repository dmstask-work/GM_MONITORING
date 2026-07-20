"""
Business Overview Tab
KPI cards, visualizations, and data tables for business performance monitoring.
"""

from dash import html, dcc, dash_table
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from logic.transformations import (
    calculate_kpi_business,
    get_revenue_trend,
    get_revenue_by_unit,
    get_top_customers,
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
    """
    Create KPI card components for Business Overview.
    
    Args:
        kpis (dict): Dictionary of KPI values
    
    Returns:
        html.Div: KPI cards grid
    """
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
        {'label': 'Total Revenue SO', 'value': fmt_currency(kpis.get('total_revenue', 0)), 'color': 'primary'},
        {'label': 'Total Orders', 'value': fmt_number(kpis.get('total_orders', 0)), 'color': 'primary'},
        {'label': 'Avg Order Value', 'value': fmt_currency(kpis.get('avg_order_value', 0)), 'color': 'primary'},
        {'label': 'Pelanggan Aktif', 'value': fmt_number(kpis.get('active_customers', 0)), 'color': 'success'},
        {'label': 'Revenue Belum Faktur', 'value': fmt_currency(kpis.get('revenue_uninvoiced', 0)), 'color': 'warning'},
        {'label': 'Order Overdue', 'value': fmt_number(kpis.get('order_overdue', 0)), 'color': 'danger'},
        {'label': 'Avg Lead Time', 'value': f'{kpis.get("avg_lead_time", 0)} Hari', 'color': 'primary'},
        {'label': 'Pengiriman Pending', 'value': fmt_number(kpis.get('pending_delivery', 0)), 'color': 'warning'},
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


def create_revenue_trend_chart(df):
    """
    Create revenue vs orders trend chart (Line & Bar Combo).
    """
    trend_data = get_revenue_trend(df)
    
    if trend_data.empty:
        return html.Div('No data available', className='chart-container')
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=trend_data['Month_Label'],
        y=trend_data['Orders'],
        name='Jumlah Order',
        yaxis='y',
        marker_color=_ACCENT,
        hovertemplate='%{y} orders<extra></extra>'
    ))
    
    fig.add_trace(go.Scatter(
        x=trend_data['Month_Label'],
        y=trend_data['Revenue'],
        name='Revenue',
        yaxis='y2',
        line=dict(color=_ACCENT_2, width=3),
        marker=dict(size=8, color=_ACCENT_2),
        hovertemplate='Rp%{y:,.0f}<extra></extra>'
    ))
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        hovermode='x unified',
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='right',
            x=1
        ),
        margin=dict(l=40, r=40, t=40, b=40),
        yaxis=dict(
            title='Jumlah Order',
            side='left',
            showgrid=True,
            gridcolor=_BORDER
        ),
        yaxis2=dict(
            title='Revenue (Rp)',
            overlaying='y',
            side='right',
            showgrid=False
        ),
        # font=dict(color=_TEXT_2),
        font=dict(color=_ACCENT)
    )
    
    return dcc.Graph(figure=fig, config={'displayModeBar': False})


def create_revenue_by_unit_chart(df):
    """Create revenue per business unit donut chart."""
    unit_data = get_revenue_by_unit(df)
    
    if unit_data.empty:
        return html.Div('No data available', className='chart-container')
    
    colors = [_ACCENT, _ACCENT_2, _SUCCESS, _WARNING, '#60A5FA', '#A78BFA']
    
    fig = px.pie(
        unit_data,
        values='Revenue',
        names='Unit',
        title=None,
        color_discrete_sequence=colors,
        hole=0.5
    )
    
    fig.update_traces(
        textposition='inside',
        textinfo='percent+label',
        hovertemplate='<b>%{label}</b><br>Revenue: Rp%{value:,.0f}<br>%{percent}<extra></extra>'
    )
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        showlegend=False,
        margin=dict(l=20, r=20, t=20, b=20),
        font=dict(color=_TEXT_2)
    )
    
    return dcc.Graph(figure=fig, config={'displayModeBar': False})


def create_top_customers_chart(df):
    """Create top 10 customers horizontal bar chart."""
    top_customers = get_top_customers(df, top_n=10)
    
    if top_customers.empty:
        return html.Div('No data available', className='chart-container')
    
    fig = px.bar(
        top_customers,
        y='Customer',
        x='Revenue',
        orientation='h',
        title=None,
        color='Revenue',
        color_continuous_scale=[_ACCENT_2, _ACCENT, _ACCENT_3],
        text_auto='.2s'
    )
    
    fig.update_traces(
        hovertemplate='<b>%{y}</b><br>Revenue: Rp%{x:,.0f}<extra></extra>',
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


def create_order_pipeline_chart(df):
    """Create order pipeline funnel chart."""
    if 'Pipeline_Stage' not in df.columns:
        return html.Div('No data available', className='chart-container')
    
    stage_order = ['Ordering', 'Cutting', 'Completing']
    stage_counts = df[df['Pipeline_Stage'].isin(stage_order)]['Pipeline_Stage'].value_counts()
    
    funnel_data = []
    for stage in stage_order:
        count = stage_counts.get(stage, 0)
        funnel_data.append({'Stage': stage, 'Count': count})
    
    funnel_df = pd.DataFrame(funnel_data)
    
    fig = go.Figure(go.Funnel(
        y=funnel_df['Stage'],
        x=funnel_df['Count'],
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


def create_revenue_by_salesman_chart(df):
    """Create revenue per salesman bar chart."""
    salesman_col = 'Salesman' if 'Salesman' in df.columns else None
    
    if not salesman_col or 'SO Price' not in df.columns:
        return html.Div('No data available', className='chart-container')
    
    salesman_data = (
        df.groupby(salesman_col)['SO Price']
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index()
    )
    salesman_data.columns = ['Salesman', 'Revenue']
    
    fig = px.bar(
        salesman_data,
        x='Salesman',
        y='Revenue',
        title=None,
        color='Revenue',
        color_continuous_scale=[_ACCENT_2, _ACCENT],
        text_auto='.2s'
    )
    
    fig.update_traces(
        hovertemplate='<b>%{x}</b><br>Revenue: Rp%{y:,.0f}<extra></extra>'
    )
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(showgrid=False, title=None),
        yaxis=dict(showgrid=True, gridcolor=_BORDER, title=None),
        coloraxis_showscale=False,
        margin=dict(l=20, r=20, t=20, b=40),
        font=dict(color=_TEXT_2)
    )
    
    return dcc.Graph(figure=fig, config={'displayModeBar': False})


def create_customer_composition_chart(df):
    """Create customer composition treemap."""
    customer_col = 'Nama Pelanggan' if 'Nama Pelanggan' in df.columns else 'Customer'
    unit_col = 'Unit Bisnis' if 'Unit Bisnis' in df.columns else None
    
    if customer_col not in df.columns or 'SO Price' not in df.columns:
        return html.Div('No data available', className='chart-container')
    
    if unit_col:
        treemap_data = df.groupby([unit_col, customer_col])['SO Price'].sum().reset_index()
        path = [unit_col, customer_col]
    else:
        treemap_data = df.groupby(customer_col)['SO Price'].sum().reset_index()
        path = [customer_col]
    
    fig = px.treemap(
        treemap_data,
        path=path,
        values='SO Price',
        title=None,
        color='SO Price',
        color_continuous_scale=[_ACCENT_2, _ACCENT, _ACCENT_3],
        hover_data={'SO Price': ':,.0f'}
    )
    
    fig.update_traces(
        hovertemplate='<b>%{label}</b><br>Revenue: Rp%{value:,.0f}<extra></extra>',
        textinfo='label+percent entry'
    )
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=10, r=10, t=10, b=10),
        coloraxis_showscale=False,
        font=dict(color=_TEXT_2)
    )
    
    return dcc.Graph(figure=fig, config={'displayModeBar': False})


def create_revenue_heatmap(df):
    """Create revenue heatmap by Unit & Category."""
    unit_col = 'Unit Bisnis' if 'Unit Bisnis' in df.columns else None
    category_col = 'Kategori' if 'Kategori' in df.columns else None
    
    if not unit_col or not category_col or 'SO Price' not in df.columns:
        return html.Div('No data available', className='data-table-container')
    
    heatmap_data = df.pivot_table(
        values='SO Price',
        index=unit_col,
        columns=category_col,
        aggfunc='sum',
        fill_value=0
    )
    
    table_header = [html.Tr([html.Th('Unit / Kategori')] + [html.Th(col) for col in heatmap_data.columns])]
    table_rows = []
    
    max_val = heatmap_data.values.max() if heatmap_data.values.size > 0 else 1
    
    for idx, row in heatmap_data.iterrows():
        cells = [html.Td(idx, style={'fontWeight': '600'})]
        for val in row:
            intensity = val / max_val if max_val > 0 else 0
            bg_color = f'rgba(244, 63, 94, {intensity * 0.6 + 0.1})'
            cells.append(
                html.Td(
                    f'Rp{val:,.0f}' if val > 0 else '-',
                    style={
                        'backgroundColor': bg_color,
                        'textAlign': 'right'
                    }
                )
            )
        table_rows.append(html.Tr(cells))
    
    table = html.Table(
        [html.Thead(table_header), html.Tbody(table_rows)],
        style={'width': '100%'}
    )
    
    return html.Div(
        className='data-table-container',
        children=[
            html.Div('Revenue Heatmap by Unit & Kategori', className='chart-title'),
            table
        ]
    )


def create_order_list_table(df):
    """Create order list detail table."""
    display_cols = ['No. SO', 'Tgl SO', 'Nama Pelanggan', 'SO Price', 'Estimasi', 'Pipeline_Stage', 'Is_Overdue']
    available_cols = [col for col in display_cols if col in df.columns]
    
    if not available_cols:
        return html.Div('No data available', className='data-table-container')
    
    table_df = df[available_cols].copy()
    
    for col in ['Tgl SO', 'Estimasi']:
        if col in table_df.columns:
            table_df[col] = table_df[col].dt.strftime('%d/%m/%Y')
    
    if 'SO Price' in table_df.columns:
        table_df['SO Price'] = table_df['SO Price'].apply(lambda x: f'Rp{x:,.0f}')
    
    if 'Is_Overdue' in table_df.columns:
        table_df['Is_Overdue'] = table_df['Is_Overdue'].apply(
            lambda x: '⚠️ Overdue' if x else '✅ On Track'
        )
    
    column_names = {
        'No. SO': 'No. SO',
        'Tgl SO': 'Tgl SO',
        'Nama Pelanggan': 'Customer',
        'SO Price': 'Harga',
        'Estimasi': 'Estimasi Selesai',
        'Pipeline_Stage': 'Stage',
        'Is_Overdue': 'Status'
    }
    table_df = table_df.rename(columns=column_names)
    
    return html.Div(
        className='data-table-container',
        children=[
            html.Div('Order List', className='chart-title'),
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
                    }
                ],
                style_as_list_view=True
            )
        ]
    )


def create_business_overview_layout(df):
    """
    Create the complete Business Overview tab layout — Stat-Led macrostructure.
    """
    kpis = calculate_kpi_business(df)
    
    layout = html.Div(
        className='tab-content',
        children=[
            html.H1(
                className='tab-header',
                children=[html.Span('Business'), ' Overview']
            ),
            
            create_kpi_cards(kpis),
            
            html.Div(
                className='grid-2',
                children=[
                    html.Div(
                        className='chart-container',
                        children=[
                            html.Div('Revenue vs Orders Trend', className='chart-title'),
                            create_revenue_trend_chart(df)
                        ]
                    ),
                    html.Div(
                        className='chart-container',
                        children=[
                            html.Div('Revenue per Unit Bisnis', className='chart-title'),
                            create_revenue_by_unit_chart(df)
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
                            html.Div('Top 10 Pelanggan', className='chart-title'),
                            create_top_customers_chart(df)
                        ]
                    ),
                    html.Div(
                        className='chart-container',
                        children=[
                            html.Div('Order Pipeline', className='chart-title'),
                            create_order_pipeline_chart(df)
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
                            html.Div('Revenue per Salesman', className='chart-title'),
                            create_revenue_by_salesman_chart(df)
                        ]
                    ),
                    html.Div(
                        className='chart-container',
                        children=[
                            html.Div('Customer Composition', className='chart-title'),
                            create_customer_composition_chart(df)
                        ]
                    ),
                ]
            ),
            
            create_revenue_heatmap(df),
            create_order_list_table(df),
        ]
    )
    
    return layout