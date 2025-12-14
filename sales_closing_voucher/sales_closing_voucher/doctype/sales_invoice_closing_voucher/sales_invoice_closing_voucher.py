import frappe
from frappe.model.document import Document
from frappe.utils import getdate, flt


class SalesInvoiceClosingVoucher(Document):
    def validate(self):
        if not self.closing_status:
            self.closing_status = "Draft"
        if not self.from_time:
            self.from_time = "06:00:00"
        self._check_duplicate_entry()
        self._recompute_totals()
        self.difference_amount = 0
    def on_submit(self):
        self._flag_invoices_closed()
        self.db_set("closing_status", "Closed")
        je = make_closing_journal_entry(self)
        if je:
            self.db_set("journal_entry", je.name)
    def on_cancel(self):
        self._unflag_invoices()
        self.db_set("closing_status", "Draft")
    def _check_duplicate_entry(self):
        """Ensure only one SICV per day per salesman and warehouse (not cancelled)."""
        if not (self.posting_date and self.salesman and self.warehouse):
            return
        existing = frappe.db.get_all(
            "Sales Invoice Closing Voucher",
            filters={
                "posting_date": self.posting_date,
                "salesman": self.salesman,
                "warehouse": self.warehouse,
                "docstatus": ["!=", 2],
                "name": ["!=", self.name],
            },
            pluck="name",
        )

        if existing:
            existing_name = existing[0]
            link = frappe.utils.get_url_to_form("Sales Invoice Closing Voucher", existing_name)
            frappe.throw(
                f"A Sales Invoice Closing Voucher (<a href='{link}' target='_blank'>{existing_name}</a>) "
                f"already exists for <b>{self.salesman}</b> in warehouse <b>{self.warehouse}</b> "
                f"on <b>{self.posting_date}</b>. Only one entry is allowed per day.<br><br>"
                f"👉 <b><a href='{link}' target='_blank'>Click here to open the existing voucher</a></b>.",
                title="Duplicate Closing Voucher Detected",
            )
    def _recompute_totals(self):
        """
        Totals logic:
        - total_sales   : sum of Sales Invoice.grand_total for unique invoices (non-return)
        - total_returns : sum of return invoice totals (absolute)
        - total_cash    : from payment_summary where MOP.type = Cash
        - total_bank    : from payment_summary where MOP.type = Bank

        IMPORTANT:
        - difference_amount must be ZERO (forced in validate)
        """
        self.total_sales = 0
        self.total_returns = 0
        self.total_cash = 0
        self.total_bank = 0

        seen = set()
        for r in (self.cash_invoices or []) + (self.bank_invoices or []):
            if not r.sales_invoice or r.sales_invoice in seen:
                continue

            inv = frappe.db.get_value(
                "Sales Invoice",
                r.sales_invoice,
                ["grand_total", "is_return"],
                as_dict=True,
            )
            if not inv:
                continue

            if inv.is_return:
                self.total_returns += abs(flt(inv.grand_total))
            else:
                self.total_sales += flt(inv.grand_total)

            seen.add(r.sales_invoice)

        for p in self.payment_summary or []:
            if not p.mode_of_payment:
                continue

            mop_type = frappe.db.get_value("Mode of Payment", p.mode_of_payment, "type")
            if mop_type == "Cash":
                self.total_cash += flt(p.amount)
            elif mop_type == "Bank":
                self.total_bank += flt(p.amount)

    def _flag_invoices_closed(self):
        for row in (self.cash_invoices or []) + (self.bank_invoices or []):
            if not row.sales_invoice:
                continue
            frappe.db.set_value(
                "Sales Invoice",
                row.sales_invoice,
                {"custom_closing_voucher": self.name, "custom_closing_status": "Closed"},
            )

    def _unflag_invoices(self):
        for row in (self.cash_invoices or []) + (self.bank_invoices or []):
            if not row.sales_invoice:
                continue
            cv = frappe.db.get_value("Sales Invoice", row.sales_invoice, "custom_closing_voucher")
            if cv == self.name:
                frappe.db.set_value(
                    "Sales Invoice",
                    row.sales_invoice,
                    {"custom_closing_voucher": None, "custom_closing_status": None},
                )

@frappe.whitelist()
def fetch_sales_invoices(company, posting_date, salesman=None, warehouse=None):
    has_closing_field = frappe.db.has_column("Sales Invoice", "custom_closing_voucher")

    filters = [
        ["Sales Invoice", "company", "=", company],
        ["Sales Invoice", "docstatus", "=", 1],
        ["Sales Invoice", "posting_date", "=", getdate(posting_date)],
    ]
    if salesman:
        filters.append(["Sales Invoice", "owner", "=", salesman])
    if warehouse:
        filters.append(["Sales Invoice Item", "warehouse", "=", warehouse])

    invoices = frappe.get_all(
        "Sales Invoice",
        filters=filters,
        fields=[
            "name",
            "customer",
            "posting_date",
            "posting_time",
            "grand_total",
            "outstanding_amount",
            "is_return",
            "owner",
        ],
        order_by="posting_time asc",
    )

    cash_rows = []
    bank_rows = []
    grouped_payments = {}
    target_invoices = set()

    for si in invoices:
        if has_closing_field and frappe.db.get_value("Sales Invoice", si.name, "custom_closing_voucher"):
            continue

        target_invoices.add(si.name)

        payments = frappe.get_all(
            "Sales Invoice Payment",
            filters={"parent": si.name},
            fields=["mode_of_payment", "amount"],
        )

        if not payments:
            continue

        for p in payments:
            if not p.mode_of_payment or not flt(p.amount):
                continue

            mop_type = frappe.db.get_value("Mode of Payment", p.mode_of_payment, "type")

            row = {
                "sales_invoice": si.name,
                "customer": si.customer,
                "posting_datetime": f"{si.posting_date} {si.posting_time}",
                "grand_total": flt(p.amount),
                "outstanding_amount": si.outstanding_amount,
                "is_return": 1 if si.is_return else 0,
                "owner": si.owner,
                "mode_of_payment": p.mode_of_payment,
            }

            if mop_type == "Cash":
                cash_rows.append(row)
            elif mop_type == "Bank":
                bank_rows.append(row)

            grouped_payments[p.mode_of_payment] = grouped_payments.get(p.mode_of_payment, 0) + flt(p.amount)

    pe_filters = {
        "company": company,
        "docstatus": 1,
        "posting_date": getdate(posting_date),
        "payment_type": "Receive",
    }

    payment_entries = frappe.get_all(
        "Payment Entry",
        filters=pe_filters,
        fields=[
            "name",
            "mode_of_payment",
            "paid_amount",
            "party_type",
            "party",
            "posting_date",
        ],
    )

    payment_entries_rows = []

    for pe in payment_entries:
        if not pe.mode_of_payment:
            continue

        refs = frappe.get_all(
            "Payment Entry Reference",
            filters={
                "parent": pe.name,
                "reference_doctype": "Sales Invoice",
                "reference_name": ["in", list(target_invoices)],
            },
            fields=["reference_name", "allocated_amount"],
        )
        if not refs:
            continue

        total_for_sicv = sum(flt(r.allocated_amount) for r in refs)
        if not total_for_sicv:
            continue

        payment_entries_rows.append(
            {
                "payment_entry": pe.name,
                "posting_datetime": f"{pe.posting_date} 00:00:00",
                "mode_of_payment": pe.mode_of_payment,
                "party_type": pe.party_type,
                "party": pe.party,
                "paid_amount": total_for_sicv,
                "reference": ", ".join(r.reference_name for r in refs),
            }
        )

        grouped_payments[pe.mode_of_payment] = grouped_payments.get(pe.mode_of_payment, 0) + total_for_sicv

    payment_summary_rows = [{"mode_of_payment": mop, "amount": amt} for mop, amt in grouped_payments.items()]

    return {
        "cash_entries": cash_rows,
        "bank_entries": bank_rows,
        "payment_summary": payment_summary_rows,
        "payment_entries": payment_entries_rows,
    }


def _get_sicv_clearing_account(company, warehouse=None):
    clearing = None
    if warehouse and frappe.db.has_column("Warehouse", "sicv_clearing_account"):
        clearing = frappe.db.get_value("Warehouse", warehouse, "sicv_clearing_account")
    if not clearing and frappe.db.has_column("Company", "sicv_clearing_account"):
        clearing = frappe.db.get_value("Company", company, "sicv_clearing_account")
    return clearing


@frappe.whitelist()
def get_mop_and_clearing_accounts(company, warehouse=None):
    result = {"mop_accounts": {}, "mop_types": {}, "clearing_account": None}
    mop_names = set()

    for m in frappe.get_all(
        "Mode of Payment Account",
        filters={"company": company},
        fields=["parent", "default_account"],
        ignore_permissions=True,
    ):
        result["mop_accounts"][m.parent] = m.default_account
        mop_names.add(m.parent)

    if mop_names:
        for mop in frappe.get_all(
            "Mode of Payment",
            filters={"name": ["in", list(mop_names)]},
            fields=["name", "type"],
        ):
            result["mop_types"][mop.name] = mop.type or ""

    result["clearing_account"] = _get_sicv_clearing_account(company, warehouse)
    return result


def make_closing_journal_entry(doc):
    """
    NEW RULE:
      - CREDIT: Cash MOP accounts (cash invoices + cash payment entries)
      - DEBIT : Warehouse SICV clearing account (one line with total cash)
    """
    clearing_account = _get_sicv_clearing_account(doc.company, doc.warehouse)
    if not clearing_account:
        frappe.throw(
            "No SICV Clearing Account found. Please set it on the Warehouse or Company "
            "via the 'SICV Clearing Account' custom field."
        )

    mop_accounts = {}
    mop_types = {}

    for m in frappe.get_all(
        "Mode of Payment Account",
        filters={"company": doc.company},
        fields=["parent", "default_account"],
        ignore_permissions=True,
    ):
        mop_accounts[m.parent] = m.default_account

    if mop_accounts:
        for mop in frappe.get_all(
            "Mode of Payment",
            filters={"name": ["in", list(mop_accounts.keys())]},
            fields=["name", "type"],
        ):
            mop_types[mop.name] = mop.type or ""

    je = frappe.new_doc("Journal Entry")
    je.voucher_type = "Journal Entry"
    je.company = doc.company
    je.posting_date = doc.posting_date
    je.user_remark = f"Sales Closing Voucher: {doc.name}"

    total_cash = 0.0

    for inv in doc.cash_invoices or []:
        if not (inv.mode_of_payment and inv.grand_total):
            continue
        if mop_types.get(inv.mode_of_payment) != "Cash":
            continue

        mop_acc = mop_accounts.get(inv.mode_of_payment)
        if not mop_acc:
            continue

        row = je.append("accounts", {})
        row.account = mop_acc
        row.credit_in_account_currency = flt(inv.grand_total)
        row.user_remark = f"{inv.mode_of_payment} - {inv.sales_invoice}"
        total_cash += flt(inv.grand_total)

    for pe in getattr(doc, "payment_entries", []) or []:
        if not (pe.mode_of_payment and pe.paid_amount):
            continue
        if mop_types.get(pe.mode_of_payment) != "Cash":
            continue

        mop_acc = mop_accounts.get(pe.mode_of_payment)
        if not mop_acc:
            continue

        row = je.append("accounts", {})
        row.account = mop_acc
        row.credit_in_account_currency = flt(pe.paid_amount)
        row.user_remark = f"{pe.mode_of_payment} - {pe.payment_entry}"
        total_cash += flt(pe.paid_amount)

    if not total_cash:
        frappe.throw("No CASH rows found to build Journal Entry.")

    dr = je.append("accounts", {})
    dr.account = clearing_account
    dr.debit_in_account_currency = total_cash
    dr.user_remark = "Cash Received - Warehouse Clearing (SICV)"

    total_debit = round(sum(flt(d.debit_in_account_currency or 0) for d in je.accounts), 2)
    total_credit = round(sum(flt(d.credit_in_account_currency or 0) for d in je.accounts), 2)
    gap = round(total_debit - total_credit, 2)
    if abs(gap) > 0:
        last = je.accounts[-1]
        if gap > 0:
            last.credit_in_account_currency = flt(last.credit_in_account_currency or 0) + gap
        else:
            last.debit_in_account_currency = flt(last.debit_in_account_currency or 0) + abs(gap)

    je.insert(ignore_permissions=True)
    je.submit()
    return je