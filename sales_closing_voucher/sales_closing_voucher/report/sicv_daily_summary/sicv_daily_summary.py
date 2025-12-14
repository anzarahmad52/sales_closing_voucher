import frappe
from frappe.utils import flt


def execute(filters=None):
    filters = filters or {}
    columns = get_columns()
    data = get_data(filters)
    return columns, data


def get_columns():
    return [
        {"label": "Posting Date", "fieldname": "posting_date", "fieldtype": "Date", "width": 95},
        {"label": "Company", "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 160},
        {"label": "Warehouse", "fieldname": "warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 180},
        {"label": "Salesman", "fieldname": "salesman", "fieldtype": "Link", "options": "User", "width": 140},
        {"label": "Voucher", "fieldname": "name", "fieldtype": "Link", "options": "Sales Invoice Closing Voucher", "width": 170},
        {"label": "Closing Status / Detail", "fieldname": "closing_status", "fieldtype": "Data", "width": 220},
        {"label": "Total Sales", "fieldname": "total_sales", "fieldtype": "Currency", "width": 120},
        {"label": "Total Returns", "fieldname": "total_returns", "fieldtype": "Currency", "width": 120},
        {"label": "Total Cash", "fieldname": "total_cash", "fieldtype": "Currency", "width": 120},
        {"label": "Total Bank", "fieldname": "total_bank", "fieldtype": "Currency", "width": 120},
        {"label": "Difference", "fieldname": "difference_amount", "fieldtype": "Currency", "width": 110},
        {"label": "Journal Entry", "fieldname": "journal_entry", "fieldtype": "Link", "options": "Journal Entry", "width": 160},
    ]


def get_data(filters):
    if not filters.get("company"):
        frappe.throw("Company is required")

    values = {
        "company": filters.get("company"),
        "from_date": filters.get("from_date"),
        "to_date": filters.get("to_date"),
    }

    conditions = [
        "sicv.company = %(company)s",
        "sicv.posting_date between %(from_date)s and %(to_date)s",
        "sicv.docstatus != 2",
    ]

    if filters.get("warehouse"):
        conditions.append("sicv.warehouse = %(warehouse)s")
        values["warehouse"] = filters.get("warehouse")

    if filters.get("salesman"):
        conditions.append("sicv.salesman = %(salesman)s")
        values["salesman"] = filters.get("salesman")

    if filters.get("closing_status"):
        conditions.append("sicv.closing_status = %(closing_status)s")
        values["closing_status"] = filters.get("closing_status")

    where = " and ".join(conditions)

    rows = frappe.db.sql(
        f"""
        select
            sicv.posting_date,
            sicv.company,
            sicv.warehouse,
            sicv.salesman,
            sicv.name,
            sicv.closing_status,
            sicv.total_sales,
            sicv.total_returns,
            sicv.total_cash,
            sicv.total_bank,
            sicv.difference_amount,
            sicv.journal_entry
        from `tabSales Invoice Closing Voucher` sicv
        where {where}
        order by sicv.posting_date asc, sicv.warehouse asc, sicv.salesman asc, sicv.name asc
        """,
        values=values,
        as_dict=True,
    )

    if not rows:
        return []

    show_breakdown = int(filters.get("show_cash_breakdown") or 0) == 1
    if not show_breakdown:
        return rows

    breakdown_choice = (filters.get("breakdown_source") or "").strip()
    mode = _parse_breakdown_mode(breakdown_choice)  

    parents = [r["name"] for r in rows]
    cash_map = get_cash_breakdown_for_parents(parents, mode)

    out = []
    for r in rows:
        out.append(r)

        breakdown = cash_map.get(r["name"], [])
        if not breakdown:
            out.append(_break_row_empty())
            continue

        for b in breakdown:
            out.append(
                {
                    "posting_date": None,
                    "company": None,
                    "warehouse": None,
                    "salesman": None,
                    "name": None,
                    "closing_status": f"↳ Cash MOP: {b.get('mode_of_payment')} ({_mode_label(mode)})",
                    "total_sales": 0,
                    "total_returns": 0,
                    "total_cash": flt(b.get("amount")),
                    "total_bank": 0,
                    "difference_amount": 0,
                    "journal_entry": None,
                }
            )

    return out


def _parse_breakdown_mode(value):

    if value.startswith("2"):
        return 2
    if value.startswith("3"):
        return 3
    return 1


def _mode_label(mode):
    if mode == 2:
        return "Cash Invoices"
    if mode == 3:
        return "Invoices+PE"
    return "Payment Summary"


def _break_row_empty():
    return {
        "posting_date": None,
        "company": None,
        "warehouse": None,
        "salesman": None,
        "name": None,
        "closing_status": "↳ (No Cash breakdown rows found)",
        "total_sales": 0,
        "total_returns": 0,
        "total_cash": 0,
        "total_bank": 0,
        "difference_amount": 0,
        "journal_entry": None,
    }


def get_cash_breakdown_for_parents(parents, mode: int):
    """
    mode:
      1 = Payment Summary (tabSICV Payment Row) filtered by MOP.type = 'Cash'
      2 = Cash Invoices table (tabSICV Invoice Row) filtered by MOP.type = 'Cash' and table=cash_invoices
      3 = Cash Invoices + Cash Payment Entries (tabSICV Invoice Row + tabSICV Payment Entry) both filtered by MOP.type='Cash'
    """
    if not parents:
        return {}

    if mode == 2:
        return _cash_breakdown_from_cash_invoices(parents)

    if mode == 3:
        return _cash_breakdown_from_invoices_plus_payment_entries(parents)

    return _cash_breakdown_from_payment_summary(parents)


def _cash_breakdown_from_payment_summary(parents):
    data = frappe.db.sql(
        """
        select
            pr.parent as sicv,
            pr.mode_of_payment as mode_of_payment,
            sum(pr.amount) as amount
        from `tabSICV Payment Row` pr
        inner join `tabMode of Payment` mop on mop.name = pr.mode_of_payment
        where
            pr.parenttype = 'Sales Invoice Closing Voucher'
            and pr.parent in %(parents)s
            and ifnull(mop.type, '') = 'Cash'
        group by pr.parent, pr.mode_of_payment
        order by pr.parent asc, pr.mode_of_payment asc
        """,
        {"parents": tuple(parents)},
        as_dict=True,
    )
    return _group_by_parent(data)


def _cash_breakdown_from_cash_invoices(parents):

    data = frappe.db.sql(
        """
        select
            ir.parent as sicv,
            ir.mode_of_payment as mode_of_payment,
            sum(ir.grand_total) as amount
        from `tabSICV Invoice Row` ir
        inner join `tabMode of Payment` mop on mop.name = ir.mode_of_payment
        where
            ir.parenttype = 'Sales Invoice Closing Voucher'
            and ir.parentfield = 'cash_invoices'
            and ir.parent in %(parents)s
            and ifnull(mop.type, '') = 'Cash'
        group by ir.parent, ir.mode_of_payment
        order by ir.parent asc, ir.mode_of_payment asc
        """,
        {"parents": tuple(parents)},
        as_dict=True,
    )
    return _group_by_parent(data)


def _cash_breakdown_from_invoices_plus_payment_entries(parents):

    inv = frappe.db.sql(
        """
        select
            ir.parent as sicv,
            ir.mode_of_payment as mode_of_payment,
            sum(ir.grand_total) as amount
        from `tabSICV Invoice Row` ir
        inner join `tabMode of Payment` mop on mop.name = ir.mode_of_payment
        where
            ir.parenttype = 'Sales Invoice Closing Voucher'
            and ir.parentfield = 'cash_invoices'
            and ir.parent in %(parents)s
            and ifnull(mop.type, '') = 'Cash'
        group by ir.parent, ir.mode_of_payment
        """,
        {"parents": tuple(parents)},
        as_dict=True,
    )

    pe = frappe.db.sql(
        """
        select
            pr.parent as sicv,
            pr.mode_of_payment as mode_of_payment,
            sum(pr.paid_amount) as amount
        from `tabSICV Payment Entry` pr
        inner join `tabMode of Payment` mop on mop.name = pr.mode_of_payment
        where
            pr.parenttype = 'Sales Invoice Closing Voucher'
            and pr.parent in %(parents)s
            and ifnull(mop.type, '') = 'Cash'
        group by pr.parent, pr.mode_of_payment
        """,
        {"parents": tuple(parents)},
        as_dict=True,
    )

    merged = {}
    for d in inv + pe:
        key = (d["sicv"], d["mode_of_payment"])
        merged[key] = flt(merged.get(key) or 0) + flt(d.get("amount"))

    data = [{"sicv": k[0], "mode_of_payment": k[1], "amount": v} for k, v in merged.items()]
    data.sort(key=lambda x: (x["sicv"], x["mode_of_payment"]))
    return _group_by_parent(data)


def _group_by_parent(data):
    out = {}
    for d in data:
        out.setdefault(d["sicv"], []).append(
            {"mode_of_payment": d.get("mode_of_payment"), "amount": flt(d.get("amount"))}
        )
    return out
