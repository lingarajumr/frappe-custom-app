import frappe

@frappe.whitelist(allow_guest=True)
def approve_supplier_quotation(docname=None, action=None):
    try:
        # Get request params (for email link)
        if not docname:
            docname = frappe.form_dict.get("docname")
        if not action:
            action = frappe.form_dict.get("action")

        if not docname or not action:
            return {"status": "error", "message": "Missing parameters: docname or action"}

        doc = frappe.get_doc("Supplier Quotation", docname)

        # Attach PDF for emails
        pdf_file = frappe.attach_print(
            "Supplier Quotation",
            doc.name,
            print_format="Standard",
            file_name=f"{doc.name}.pdf"
        )

        # Base URL for email links
        base_url = frappe.utils.get_url()

        # --------------------------------------------
        # 1️⃣ DEPARTMENT HEAD APPROVAL
        # --------------------------------------------
        if action == "approve_dept":
            doc.custom_department_head_approval = "Approved"
            doc.custom_workflow_state = "Pending CEO Approval"

            company = frappe.get_doc("Company", doc.company)
            ceo_email = company.get("custom_ceo_email")

            if ceo_email:
                approve_link = (
                    f"{base_url}/api/method/key.api.approval_flow.approve_supplier_quotation"
                    f"?docname={docname}&action=approve_ceo"
                )
                reject_link = (
                    f"{base_url}/api/method/key.api.approval_flow.approve_supplier_quotation"
                    f"?docname={docname}&action=reject_ceo"
                )

                send_email(
                    recipients=[ceo_email],
                    subject=f"CEO Approval Required for {docname}",
                    message=f"""
                        <p>Dear CEO,</p>
                        <p>The Department Head has approved Supplier Quotation <b>{docname}</b>.</p>
                        <p>Please review and take action:</p>
                        <p>
                          <a href="{approve_link}" style="padding:10px;background:#28a745;color:#fff;border-radius:6px;text-decoration:none;">Approve</a>
                          &nbsp;
                          <a href="{reject_link}" style="padding:10px;background:#dc3545;color:#fff;border-radius:6px;text-decoration:none;">Reject</a>
                        </p>
                    """,
                    attachments=[pdf_file]
                )

        elif action == "reject_dept":
            doc.custom_department_head_approval = "Rejected"
            doc.custom_workflow_state = "Rejected by Department Head"

        # --------------------------------------------
        # 2️⃣ CEO APPROVAL
        # --------------------------------------------
        elif action == "approve_ceo":
            doc.custom_ceo_approval = "Approved"
            doc.custom_workflow_state = "Pending Finance Approval"

            company = frappe.get_doc("Company", doc.company)
            finance_email = company.get("custom_finanace_head_email")

            if finance_email:
                approve_link = (
                    f"{base_url}/api/method/key.api.approval_flow.approve_supplier_quotation"
                    f"?docname={docname}&action=approve_finance"
                )
                reject_link = (
                    f"{base_url}/api/method/key.api.approval_flow.approve_supplier_quotation"
                    f"?docname={docname}&action=reject_finance"
                )

                send_email(
                    recipients=[finance_email],
                    subject=f"Finance Approval Required for {docname}",
                    message=f"""
                        <p>Dear Finance Head,</p>
                        <p>The CEO has approved Supplier Quotation <b>{docname}</b>.</p>
                        <p>Please review and take action:</p>
                        <p>
                          <a href="{approve_link}" style="padding:10px;background:#28a745;color:#fff;border-radius:6px;text-decoration:none;">Approve</a>
                          &nbsp;
                          <a href="{reject_link}" style="padding:10px;background:#dc3545;color:#fff;border-radius:6px;text-decoration:none;">Reject</a>
                        </p>
                    """,
                    attachments=[pdf_file]
                )

        elif action == "reject_ceo":
            doc.custom_ceo_approval = "Rejected"
            doc.custom_workflow_state = "Rejected by CEO"

        # --------------------------------------------
        # 3️⃣ FINANCE APPROVAL
        # --------------------------------------------
        elif action == "approve_finance":
            doc.custom_finance_head_approval = "Approved"
            doc.custom_workflow_state = "Approved by Finance Head"

        elif action == "reject_finance":
            doc.custom_finance_head_approval = "Rejected"
            doc.custom_workflow_state = "Rejected by Finance Head"

        else:
            return {"status": "error", "message": f"Invalid action: {action}"}

        # Save & Commit
        doc.save(ignore_permissions=True)
        frappe.db.commit()

        frappe.log_error(f"Action '{action}' successful for {docname}",
                         "Supplier Quotation Approval Flow")

        return {
            "status": "success",
            "message": f"Action '{action}' applied successfully. Workflow State: {doc.custom_workflow_state}"
        }

    except Exception as e:
        frappe.log_error(f"ERROR during {action} for {docname}: {str(e)}", "Approval Flow Error")
        return {"status": "error", "message": str(e)}


def send_email(recipients, subject, message, attachments=None):
    """Reusable email sender"""
    frappe.sendmail(
        recipients=recipients,
        subject=subject,
        message=message,
        attachments=attachments
    )
