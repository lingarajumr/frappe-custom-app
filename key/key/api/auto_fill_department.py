import frappe

def auto_fill_department(doc, method):
    try:
        frappe.log_error(f"--- Starting Department Auto-Fill for SQ: {doc.name or 'New Doc'} ---",
                         "Supplier Quotation Dept Auto-Fill")

        # If already filled, skip
        if doc.custom_department:
            frappe.log_error("Department already filled. Skipping auto-fill.",
                             "Supplier Quotation Dept Auto-Fill")
            return

        department = None
        rfq_id = None

        # Case 1: Direct RFQ link exists (field could be 'rfq' or 'request_for_quotation')
        for field in ["rfq", "request_for_quotation"]:
            if field in doc.as_dict() and doc.get(field):
                rfq_id = doc.get(field)
                frappe.log_error(f"Found RFQ link '{field}' with value: {rfq_id}",
                                 "Supplier Quotation Dept Auto-Fill")

                department = frappe.db.get_value(
                    "Request for Quotation",
                    rfq_id,
                    "custom_department"
                )
                break

        # Case 2: Try to fetch from first item
        if not department and doc.get("items"):
            first_item = doc.get("items")[0]
            if first_item.get("request_for_quotation"):
                rfq_id = first_item.get("request_for_quotation")

                frappe.log_error(f"Found RFQ via SQ Item: {rfq_id}",
                                 "Supplier Quotation Dept Auto-Fill")

                department = frappe.db.get_value(
                    "Request for Quotation",
                    rfq_id,
                    "custom_department"
                )

        # Apply department
        if department:
            doc.custom_department = department
            frappe.log_error(f"✅ Department successfully fetched: {department}",
                             "Supplier Quotation Dept Auto-Fill")
        else:
            frappe.log_error("⚠️ No department found for this Supplier Quotation.",
                             "Supplier Quotation Dept Auto-Fill")

        frappe.log_error("--- Department Auto-Fill Completed Successfully ---",
                         "Supplier Quotation Dept Auto-Fill")

    except Exception as e:
        frappe.log_error(f"❌ Error during Department Auto-Fill: {str(e)}",
                         "Supplier Quotation Dept Auto-Fill")
