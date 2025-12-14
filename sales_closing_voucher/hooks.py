app_name = "sales_closing_voucher"
app_title = "Sales Closing Voucher"
app_publisher = "Sales Closing Voucher "
app_description = "Sales Closing Voucher "
app_email = "anzarahmad52@gmail.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "sales_closing_voucher",
# 		"logo": "/assets/sales_closing_voucher/logo.png",
# 		"title": "Sales Closing Voucher",
# 		"route": "/sales_closing_voucher",
# 		"has_permission": "sales_closing_voucher.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/sales_closing_voucher/css/sales_closing_voucher.css"
# app_include_js = "/assets/sales_closing_voucher/js/sales_closing_voucher.js"

# include js, css files in header of web template
# web_include_css = "/assets/sales_closing_voucher/css/sales_closing_voucher.css"
# web_include_js = "/assets/sales_closing_voucher/js/sales_closing_voucher.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "sales_closing_voucher/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
doctype_js = {
    "Sales Invoice Closing Voucher": "public/js/sales_invoice_closing_voucher.js"
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "sales_closing_voucher/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "sales_closing_voucher.utils.jinja_methods",
# 	"filters": "sales_closing_voucher.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "sales_closing_voucher.install.before_install"
# after_install = "sales_closing_voucher.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "sales_closing_voucher.uninstall.before_uninstall"
# after_uninstall = "sales_closing_voucher.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "sales_closing_voucher.utils.before_app_install"
# after_app_install = "sales_closing_voucher.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "sales_closing_voucher.utils.before_app_uninstall"
# after_app_uninstall = "sales_closing_voucher.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "sales_closing_voucher.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"sales_closing_voucher.tasks.all"
# 	],
# 	"daily": [
# 		"sales_closing_voucher.tasks.daily"
# 	],
# 	"hourly": [
# 		"sales_closing_voucher.tasks.hourly"
# 	],
# 	"weekly": [
# 		"sales_closing_voucher.tasks.weekly"
# 	],
# 	"monthly": [
# 		"sales_closing_voucher.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "sales_closing_voucher.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "sales_closing_voucher.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "sales_closing_voucher.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["sales_closing_voucher.utils.before_request"]
# after_request = ["sales_closing_voucher.utils.after_request"]

# Job Events
# ----------
# before_job = ["sales_closing_voucher.utils.before_job"]
# after_job = ["sales_closing_voucher.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"sales_closing_voucher.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }
fixtures = [
    {
        "doctype": "Custom Field",
        "filters": [
            ["dt", "in", [
                "Sales Invoice",
                "Company",
                "Warehouse",
                "Journal Entry Account"
            ]]
        ]
    }
]

