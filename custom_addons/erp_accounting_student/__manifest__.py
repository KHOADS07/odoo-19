{
    "name": "ERP Accounting Student",
    "version": "19.0.1.0.0",
    "category": "Accounting",
    "summary": "Student module for ERP Accounting",
    "license": "LGPL-3",
    "depends": ["base", "account"],
    "data": [
        "security/groups.xml",
        "security/ir.model.access.csv",
        "security/rules.xml",
        "views/account_move_views.xml",
        "views/account_payment_views.xml",
    ],
    "demo": [
        "demo/demo_master_data.xml",
    ],
    "installable": True,
    "application": True,
}