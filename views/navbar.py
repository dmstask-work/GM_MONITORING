"""
Navbar Component
N1b canonical 3-section SaaS navigation — Business Overview, Production, Finance & Invoice.
"""

from dash import html, dcc


def create_navbar():
    """
    Create the sticky navigation bar with 3 tabs.

    Returns:
        html.Div: Navbar component
    """
    navbar = html.Div(
        className='navbar-glass',
        children=[
            # Left: Brand wordmark
            html.Div(
                className='navbar-brand',
                children=[
                    html.Span('ISA'), 'GRAFIKA'
                ]
            ),

            # Center: Tab navigation
            html.Div(
                className='navbar-tabs',
                children=[
                    dcc.Link(
                        'Business Overview',
                        href='/business-overview',
                        className='navbar-tab',
                        id='tab-business'
                    ),
                    dcc.Link(
                        'Production',
                        href='/production',
                        className='navbar-tab',
                        id='tab-production'
                    ),
                    dcc.Link(
                        'Finance & Invoice',
                        href='/finance',
                        className='navbar-tab',
                        id='tab-finance'
                    ),
                ]
            ),

            # Right: Logo
            html.Img(
                src='/assets/company_logo.png',
                className='navbar-logo',
                alt='ISAGRAFIKA'
            ),
        ]
    )

    return navbar