frappe.query_reports['SICV Daily Summary'] = {
  filters: [
    {
      fieldname: 'company',
      label: __('Company'),
      fieldtype: 'Link',
      options: 'Company',
      reqd: 1
    },
    {
      fieldname: 'from_date',
      label: __('From Date'),
      fieldtype: 'Date',
      default: frappe.datetime.get_today(),
      reqd: 1
    },
    {
      fieldname: 'to_date',
      label: __('To Date'),
      fieldtype: 'Date',
      default: frappe.datetime.get_today(),
      reqd: 1
    },
    {
      fieldname: 'warehouse',
      label: __('Warehouse'),
      fieldtype: 'Link',
      options: 'Warehouse'
    },
    {
      fieldname: 'salesman',
      label: __('Salesman'),
      fieldtype: 'Link',
      options: 'User'
    },
    {
      fieldname: 'closing_status',
      label: __('Closing Status'),
      fieldtype: 'Select',
      options: '\nDraft\nApproved\nClosed'
    },

    {
      fieldname: 'show_cash_breakdown',
      label: __('Show Cash Breakdown by Mode of Payment'),
      fieldtype: 'Check',
      default: 0
    },

    {
      fieldname: 'breakdown_source',
      label: __('Breakdown Source'),
      fieldtype: 'Select',
      options: '1 - Payment Summary (Cash)\n2 - Cash Invoices (Cash)\n3 - Cash Invoices + Cash Payment Entries (Cash)',
      default: '1 - Payment Summary (Cash)',
      depends_on: 'eval:doc.show_cash_breakdown==1'
    }
  ]
};
