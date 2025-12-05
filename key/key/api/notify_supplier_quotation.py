import frappe

@frappe.whitelist(allow_guest=True)
def approve_supplier_quotation(docname, action):
    try:
        doc = frappe.get_doc("Supplier Quotation", docname)

        frappe.log_error(f"DEBUG: Supplier Quotation submitted - {doc.name}",
                         "Supplier Quotation Approval")

        # Get department
        department = doc.get("custom_department")
        if not department:
            frappe.log_error("No department linked to Supplier Quotation",
                             "Supplier Quotation Approval")
            return {"status": "error", "message": "No department found"}

        dept_doc = frappe.get_doc("Department", department)
        dept_head = dept_doc.get("custom_department_head")
        dept_email = dept_doc.get("custom_department_head_email")

        if not dept_email and dept_head:
            dept_email = frappe.db.get_value("User", dept_head, "email")

        if not dept_email:
            frappe.log_error("No department head email found!",
                             "Supplier Quotation Approval")
            return {"status": "error", "message": "Department head email missing"}

        # Attach PDF
        pdf_file = frappe.attach_print(
            "Supplier Quotation",
            doc.name,
            print_format="Standard",
            file_name=f"{doc.name}.pdf",
        )

        # URLs
        base_url = frappe.utils.get_url()
        approve_link = (
            f"{base_url}/api/method/key.api.notify_supplier_quotation.approve_supplier_quotation"
            f"?docname={doc.name}&action=approve_dept"
        )
        reject_link = (
            f"{base_url}/api/method/key.api.notify_supplier_quotation.approve_supplier_quotation"
            f"?docname={doc.name}&action=reject_dept"
        )
        login_link = f"{base_url}/login"

        # Email Content
        subject = f"Approval Required: Supplier Quotation {doc.name}"
        message = f"""
            <p>Dear {dept_head or 'Department Head'},</p>

            <p>A new Supplier Quotation <b>{doc.name}</b> has been submitted for your approval.</p>

            <p>
                <b>Supplier:</b> {doc.supplier}<br>
                <b>Company:</b> {doc.company}<br>
                <b>Total:</b> {doc.grand_total} {doc.currency}
            </p>

            <hr>

            <p>Please login to the ERP portal if required:</p>
            <p>
                <a href="{login_link}" 
                    style="padding:10px 18px;background-color:#007bff;color:white;border-radius:6px;text-decoration:none;">
                    🔐 Login
                </a>
            </p>

            <hr>

            <p>After logging in, you can review the attached quotation:</p>
            <p>
                <a href="{approve_link}" 
                    style="padding:10px 18px;background-color:#28a745;color:white;border-radius:6px;text-decoration:none;">
                    ✅ Approve
                </a>
                &nbsp;&nbsp;
                <a href="{reject_link}" 
                    style="padding:10px 18px;background-color:#dc3545;color:white;border-radius:6px;text-decoration:none;">
                    ❌ Reject
                </a>
            </p>

            <p>Regards,<br><b>ERPNext Approval System</b></p>
        """

        # Send email
        frappe.sendmail(
            recipients=[dept_email],
            subject=subject,
            message=message,
            attachments=[pdf_file],
        )

        frappe.log_error(
            f"Email sent to {dept_email} with Supplier Quotation PDF",
            "Supplier Quotation Approval"
        )

        return {"status": "success", "message": "Email sent"}

    except Exception as e:
        frappe.log_error(f"ERROR: {str(e)}", "Supplier Quotation Approval")
        return {"status": "error", "message": str(e)}
