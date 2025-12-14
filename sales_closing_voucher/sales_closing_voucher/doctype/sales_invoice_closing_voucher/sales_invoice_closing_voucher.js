frappe.ui.form.on('Sales Invoice Closing Voucher', {
  refresh(frm) {
    if (frm.is_new()) {
      frm.set_value('posting_date', frappe.datetime.get_today());

      if (!frm.doc.from_time) {
        frm.set_value('from_time', '06:00:00');
      }

      if (!frm.doc.closing_status) {
        frm.set_value('closing_status', 'Draft');
      }
    }

    const colors = { Draft: 'orange', Approved: 'blue', Closed: 'green' };
    frm.dashboard.clear_headline();
    frm.dashboard.set_headline_alert(
      `Status: ${frm.doc.closing_status || 'Draft'}`,
      colors[frm.doc.closing_status] || 'gray'
    );

    if (frm.doc.docstatus === 0) {
      frm.add_custom_button(
        '📦 Fetch Sales Invoices',
        () => fetch_invoices(frm),
        __('Actions')
      );
      frm.add_custom_button(
        '🧾 Build Accounting Entries',
        () => build_entries(frm),
        __('Actions')
      );
    }

    if (frm.doc.docstatus === 1 && frm.doc.journal_entry) {
      frm.add_custom_button(
        '🔍 View Journal Entry',
        () => frappe.set_route('Form', 'Journal Entry', frm.doc.journal_entry),
        __('Actions')
      );
    }

    frm.dashboard.add_indicator(
      `💰 Total Sales: ${format_currency(frm.doc.total_sales || 0, frm.doc.currency)}`,
      'blue'
    );
    frm.dashboard.add_indicator(
      `💵 Total Cash: ${format_currency(frm.doc.total_cash || 0, frm.doc.currency)}`,
      'green'
    );
    frm.dashboard.add_indicator(
      `🏦 Total Bank: ${format_currency(frm.doc.total_bank || 0, frm.doc.currency)}`,
      'purple'
    );
    frm.dashboard.add_indicator(
      `🔁 Returns: ${format_currency(frm.doc.total_returns || 0, frm.doc.currency)}`,
      'orange'
    );
  }
});

async function fetch_invoices(frm) {
  if (!frm.doc.company || !frm.doc.posting_date) {
    frappe.msgprint(__('Company and Posting Date required.'));
    return;
  }

  const res = await frappe.call({
    method:
      'sales_closing_voucher.sales_closing_voucher.doctype.sales_invoice_closing_voucher.sales_invoice_closing_voucher.fetch_sales_invoices',
    args: {
      company: frm.doc.company,
      posting_date: frm.doc.posting_date,
      salesman: frm.doc.salesman || null,
      warehouse: frm.doc.warehouse || null
    }
  });

  if (!res.message) return;

  frm.clear_table('cash_invoices');
  frm.clear_table('bank_invoices');
  frm.clear_table('payment_summary');
  if (frm.fields_dict['payment_entries']) {
    frm.clear_table('payment_entries');
  }

  const cash_entries = res.message.cash_entries || [];
  const bank_entries = res.message.bank_entries || [];
  const payment_summary = res.message.payment_summary || [];
  const payment_entries = res.message.payment_entries || [];

  cash_entries.forEach(i => {
    const d = frm.add_child('cash_invoices');
    Object.assign(d, i);
  });

  bank_entries.forEach(i => {
    const d = frm.add_child('bank_invoices');
    Object.assign(d, i);
  });

  payment_summary.forEach(p => {
    const d = frm.add_child('payment_summary');
    Object.assign(d, p);
  });

  if (frm.fields_dict['payment_entries']) {
    payment_entries.forEach(pe => {
      const d = frm.add_child('payment_entries');
      Object.assign(d, pe);
    });
  }

  frm.refresh_fields(['cash_invoices', 'bank_invoices', 'payment_summary', 'payment_entries']);

  const cash_total = cash_entries.reduce((sum, r) => sum + flt(r.grand_total || 0), 0);
  const bank_total = bank_entries.reduce((sum, r) => sum + flt(r.grand_total || 0), 0);

  setTimeout(() => {
    add_table_totals('cash_invoices', cash_total, frm);
    add_table_totals('bank_invoices', bank_total, frm);
  }, 400);

  frappe.show_alert({
    message: `✅ Invoices fetched. Cash Invoices Total: ${format_currency(
      cash_total,
      frm.doc.currency
    )} | Bank Invoices Total: ${format_currency(bank_total, frm.doc.currency)}`,
    indicator: 'green'
  });
}

function add_table_totals(fieldname, total, frm) {
  const $wrapper = $(`[data-fieldname='${fieldname}']`);
  if (!$wrapper.length) return;
  $wrapper.find('.sicv-total-row').remove();

  const label = frm.fields_dict[fieldname].df.label || fieldname;
  const $totalRow = $(`
    <div class="sicv-total-row text-right"
         style="font-weight:600; border-top:1px solid #ccc; margin-top:8px; padding:6px 12px;">
      Total ${label}: <span style="color:#007bff;">${format_currency(total, frm.doc.currency)}</span>
    </div>
  `);
  $wrapper.append($totalRow);
}

async function build_entries(frm) {
  frm.clear_table('accounting_entries');

  const res = await frappe.call({
    method:
      'sales_closing_voucher.sales_closing_voucher.doctype.sales_invoice_closing_voucher.sales_invoice_closing_voucher.get_mop_and_clearing_accounts',
    args: {
      company: frm.doc.company,
      warehouse: frm.doc.warehouse || null
    }
  });

  const mop_accounts = res.message?.mop_accounts || {};
  const mop_types    = res.message?.mop_types || {};
  const clearing_account = res.message?.clearing_account || '';

  if (!clearing_account) {
    frappe.msgprint(__('No SICV Clearing Account found. Please set it on Warehouse or Company.'));
    return;
  }

  const cash_invoices   = frm.doc.cash_invoices || [];
  const payment_entries = frm.doc.payment_entries || [];

  if (!cash_invoices.length && !payment_entries.length) {
    frappe.msgprint(__('No cash data found to build accounting entries.'));
    return;
  }

  let total_cash = 0;

  cash_invoices.forEach(inv => {
    if (!inv.sales_invoice || !inv.mode_of_payment || !inv.grand_total) return;

    const mop_type = mop_types[inv.mode_of_payment] || '';
    if (mop_type !== 'Cash') return;

    const mop_acc = mop_accounts[inv.mode_of_payment] || '';
    if (!mop_acc) return;

    const row = frm.add_child('accounting_entries');
    row.account = mop_acc;
    row.credit  = inv.grand_total;
    row.remarks = `${inv.mode_of_payment} - ${inv.sales_invoice}`;

    total_cash += flt(inv.grand_total);
  });

  payment_entries.forEach(pe => {
    if (!pe.mode_of_payment || !pe.paid_amount) return;

    const mop_type = mop_types[pe.mode_of_payment] || '';
    if (mop_type !== 'Cash') return;

    const mop_acc = mop_accounts[pe.mode_of_payment] || '';
    if (!mop_acc) return;

    const row = frm.add_child('accounting_entries');
    row.account = mop_acc;
    row.credit  = pe.paid_amount;
    row.remarks = `${pe.mode_of_payment} - ${pe.payment_entry}`;

    total_cash += flt(pe.paid_amount);
  });

  if (!total_cash) {
    frappe.msgprint(__('No CASH rows found to build accounting entries.'));
    frm.refresh_field('accounting_entries');
    return;
  }

  const dr = frm.add_child('accounting_entries');
  dr.account = clearing_account;
  dr.debit   = total_cash;
  dr.remarks = 'Cash Received - Warehouse Clearing (SICV)';

  frm.refresh_field('accounting_entries');

  if (frm.doc.closing_status !== 'Approved') {
    frm.set_value('closing_status', 'Approved');
    await frm.save();
  }

  frappe.show_alert({
    message: `
      ✅ Cash JE preview built (New Rule).<br>
      💵 Total Cash (Invoices + PEs): <b>${format_currency(total_cash, frm.doc.currency)}</b><br>
      🧾 Debit: Clearing | Credit: Cash MOP<br>
      ✅ Status updated to: <b>Approved</b>
    `,
    indicator: 'green'
  });
}
