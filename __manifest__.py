{
    'name': 'POS API Integration',
    'version': '18.0.1.0.0',
    'summary': 'Integration with Limerr POS API',
    'description': """
        POS API Integration Module
        =========================
        
        This module provides integration with Limerr POS API:
        - Authentication with POS API
        - Store authentication details
        - Manage POS integration settings
        - Smart menu system for easy access
    """,
    'category': 'Point of Sale',
    'author': 'Your Company',
    'website': 'https://yourcompany.com',
    'depends': [
        'base',
        'point_of_sale',
    ],
    'data': [
        'views/pos_api_views.xml',
        'views/menu.xml',
        'security/ir.model.access.csv',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}
