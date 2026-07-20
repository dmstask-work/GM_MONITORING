"""
Main Entry Point
Dash application initialization, layout assembly, routing, and callback registration.
"""

import os
from dotenv import load_dotenv
import dash
from dash import dcc, html, Input, Output, callback
import dash_bootstrap_components as dbc

from logic.data_loader import load_data, cache
from logic.transformations import clean_data
from views.navbar import create_navbar
from views.business_overview import create_business_overview_layout
from views.production import create_production_layout
from views.finance import create_finance_layout

# Load environment variables
load_dotenv()

# Initialize Dash app with Bootstrap theme and custom CSS
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True,
    title='ISAGRAFIKA - Executive Dashboard',
    update_title=None
)

# Initialize cache
cache.init_app(app.server)

# Register custom CSS
app.index_string = '''
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        <link rel="stylesheet" href="/assets/style.css">
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
'''


def create_layout():
    """
    Create the main application layout with navbar and page content.
    
    Returns:
        html.Div: Main application layout
    """
    return html.Div(
        children=[
            # URL location tracker for routing
            dcc.Location(id='url', refresh=False),
            
            # Navbar
            create_navbar(),
            
            # Page content
            html.Div(id='page-content'),
            
            # Loading overlay
            dcc.Loading(
                id='loading-overlay',
                type='circle',
                color='#F43F5E',
                children=html.Div(id='loading-output', style={'display': 'none'})
            ),
        ]
    )


app.layout = create_layout()


# ============================================
# Routing Callbacks
# ============================================

@callback(
    Output('page-content', 'children'),
    [Input('url', 'pathname')]
)
def display_page(pathname):
    """
    Route to the appropriate page based on URL pathname.
    Default page is Business Overview.
    
    Args:
        pathname (str): URL path from dcc.Location
    
    Returns:
        html.Div: Page layout for the selected tab
    """
    try:
        # Load and clean data
        raw_df = load_data(use_cache=True)
        df = clean_data(raw_df)
    except Exception as e:
        # Return error state if data loading fails
        return html.Div(
            className='tab-content',
            children=[
                html.Div(
                    className='chart-container',
                    style={'textAlign': 'center', 'padding': '60px'},
                    children=[
                        html.H2('Data Loading Error', style={'color': '#F43F5E', 'marginBottom': '20px'}),
                        html.P(
                            f'Unable to load data from Google Sheets. Please check your configuration.',
                            style={'color': 'rgba(255,255,255,0.7)', 'marginBottom': '10px'}
                        ),
                        html.P(
                            f'Error: {str(e)}',
                            style={'color': 'rgba(255,255,255,0.5)', 'fontSize': '0.875rem'}
                        ),
                        html.Hr(style={'borderColor': 'rgba(255,255,255,0.1)', 'margin': '30px 0'}),
                        html.P(
                            'Make sure your .env file is configured with valid SPREADSHEET_ID, SHEET_NAME, and GOOGLE_SERVICE_ACCOUNT_JSON.',
                            style={'color': 'rgba(255,255,255,0.5)', 'fontSize': '0.75rem'}
                        )
                    ]
                )
            ]
        )
    
    # Route to the appropriate page
    if pathname == '/production' or pathname == '/production/':
        return create_production_layout(df)
    elif pathname == '/finance' or pathname == '/finance/':
        return create_finance_layout(df)
    else:
        # Default to Business Overview
        return create_business_overview_layout(df)


# ============================================
# Navbar Active Tab Callback
# ============================================

@callback(
    [Output('tab-business', 'className'),
     Output('tab-production', 'className'),
     Output('tab-finance', 'className')],
    [Input('url', 'pathname')]
)
def update_active_tab(pathname):
    """
    Update the active tab styling in the navbar based on current URL.
    
    Args:
        pathname (str): Current URL pathname
    
    Returns:
        tuple: CSS class names for each tab
    """
    base_class = 'navbar-tab'
    
    if pathname == '/production' or pathname == '/production/':
        return base_class, f'{base_class} active', base_class
    elif pathname == '/finance' or pathname == '/finance/':
        return base_class, base_class, f'{base_class} active'
    else:
        return f'{base_class} active', base_class, base_class


# ============================================
# Server Entry Point
# ============================================

server = app.server

if __name__ == '__main__':
    # Get debug mode from environment
    debug = os.getenv('DASH_DEBUG', 'False').lower() == 'true'
    
    # Run the app
    app.run(
        debug=debug,
        host='0.0.0.0',
        port=8050
    )