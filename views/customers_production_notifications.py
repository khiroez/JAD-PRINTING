"""
JAD PRINTING SHOP - Customers, Production & Notifications Views
Full CRM, production board with stage movement, and notification system.
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from database import (
    get_session, get_all_customers, get_customer, create_customer,
    update_customer, get_orders, get_order, update_order_status,
    create_notification, get_notifications
)
from models import ORDER_STATUSES, Order
from utils import (
    format_currency, get_status_color,
    send_email, send_sms, get_order_notification_template
)


# ═══════════════════════════════════════════════════════════════════════════
# CUSTOMERS (CRM)
# ═══════════════════════════════════════════════════════════════════════════

def show_customers():
    st.markdown("## Customers")
    st.caption("Customer relationship management")

    tab1, tab2, tab3, tab4 = st.tabs(["All Customers", "Add Customer", "Customer Details", "Customer Portal"])

    # ── Tab 1: All Customers ──
    with tab1:
        with get_session() as session:
            customers = get_all_customers(session)

            if customers:
                search = st.text_input("Search customers by name, phone, or email...", key="cust_search")
                filtered = customers
                if search:
                    search_lower = search.lower()
                    filtered = [c for c in customers if search_lower in c.name.lower()
                                or (c.phone and search_lower in c.phone)
                                or (c.email and search_lower in c.email.lower())]

                st.metric("Matching Customers", len(filtered))

                data = []
                for c in filtered:
                    order_count = len(c.orders) if c.orders else 0
                    total_spent = sum(o.total_amount or 0 for o in c.orders if o.status == 'Completed') if c.orders else 0
                    data.append({
                        "Name": c.name,
                        "Phone": c.phone or "—",
                        "Email": c.email or "—",
                        "GCash": c.gcash_number or "—",
                        "Orders": order_count,
                        "Total Spent": format_currency(total_spent),
                        "Since": c.created_at.strftime('%Y-%m-%d') if c.created_at else "—",
                    })
                st.dataframe(pd.DataFrame(data), width='stretch', hide_index=True)
            else:
                st.info("No customers yet. Add your first customer!")

    # ── Tab 2: Add Customer ──
    with tab2:
        st.markdown("### Add New Customer")

        col1, col2 = st.columns(2)
        with col1:
            nc_name = st.text_input("Customer Name *", key="nc_name")
            nc_phone = st.text_input("Phone Number", placeholder="09XX-XXX-XXXX", key="nc_phone")
            nc_email = st.text_input("Email Address", key="nc_email")
        with col2:
            nc_gcash = st.text_input("GCash Number", placeholder="09XX-XXX-XXXX", key="nc_gcash")
            nc_address = st.text_area("Address", key="nc_address")

        nc_notes = st.text_area("Notes (preferences, special instructions, etc.)", key="nc_notes")

        if st.button("Add Customer", type="primary", width='stretch', key="nc_submit"):
            if not nc_name:
                st.error("Customer name is required!")
            else:
                with get_session() as session:
                    create_customer(
                        session,
                        name=nc_name,
                        phone=nc_phone,
                        email=nc_email,
                        gcash_number=nc_gcash,
                        address=nc_address,
                        notes=nc_notes,
                    )
                st.success(f"Customer **{nc_name}** added!")
                st.rerun()

    # ── Tab 3: Customer Details ──
    with tab3:
        with get_session() as session:
            customers = get_all_customers(session)
            if customers:
                cust_names = [c.name for c in customers]
                selected = st.selectbox("Select Customer", cust_names, key="cd_select")

                cust = None
                for c in customers:
                    if c.name == selected:
                        cust = get_customer(session, c.id)
                        break

                if cust:
                    cid = cust.id  # used for unique widget keys
                    st.divider()

                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown(f"### {cust.name}")
                        st.write(f"**Phone:** {cust.phone or '—'}")
                        st.write(f"**Email:** {cust.email or '—'}")
                        st.write(f"**GCash:** {cust.gcash_number or '—'}")
                        st.write(f"**Address:** {cust.address or '—'}")
                        if cust.notes:
                            st.info(f"**Notes:** {cust.notes}")
                    with col2:
                        if cust.orders:
                            total_orders = len(cust.orders)
                            total_spent = sum(o.total_amount or 0 for o in cust.orders if o.status == 'Completed')
                            active_orders = len([o for o in cust.orders if o.status not in ('Completed', 'Cancelled')])
                            outstanding = sum(o.balance for o in cust.orders if o.balance > 0 and o.status != 'Cancelled')
                            st.metric("Total Orders", total_orders)
                            st.metric("Total Spent", format_currency(total_spent))
                            st.metric("Active Orders", active_orders)
                            st.metric("Outstanding Balance", format_currency(outstanding))
                        else:
                            st.info("No orders yet for this customer.")

                    # Edit customer - keys include customer ID so form resets on switch
                    with st.expander("Edit Customer Info"):
                        ec1, ec2 = st.columns(2)
                        with ec1:
                            edit_name = st.text_input("Name", value=cust.name, key=f"ec_name_{cid}")
                            edit_phone = st.text_input("Phone", value=cust.phone or "", key=f"ec_phone_{cid}")
                            edit_email = st.text_input("Email", value=cust.email or "", key=f"ec_email_{cid}")
                        with ec2:
                            edit_gcash = st.text_input("GCash", value=cust.gcash_number or "", key=f"ec_gcash_{cid}")
                            edit_address = st.text_area("Address", value=cust.address or "", key=f"ec_address_{cid}")
                        edit_notes = st.text_area("Notes", value=cust.notes or "", key=f"ec_notes_{cid}")

                        if st.button("Save Changes", key=f"ec_save_{cid}", type="primary",
                                     width='stretch'):
                            with get_session() as s2:
                                update_customer(s2, cust.id,
                                                name=edit_name, phone=edit_phone,
                                                email=edit_email, gcash_number=edit_gcash,
                                                address=edit_address, notes=edit_notes)
                            st.success("Customer info updated!")
                            st.rerun()

                    # Delete customer
                    with st.expander("Delete Customer"):
                        active_count = len([o for o in cust.orders if o.status not in ('Completed', 'Cancelled')]) if cust.orders else 0
                        if active_count > 0:
                            st.warning(f"This customer has {active_count} active order(s). Complete or cancel them before deleting.")
                        else:
                            st.warning("This will permanently remove the customer from the system. Their past orders will show as 'Walk-in'.")
                            if st.button("Delete This Customer", key=f"del_cust_{cid}",
                                         type="primary", width='stretch'):
                                with get_session() as s2:
                                    from models import Customer
                                    # Unlink orders from customer
                                    for o in s2.query(Order).filter(Order.customer_id == cust.id).all():
                                        o.customer_id = None
                                    # Delete customer
                                    c_obj = s2.query(Customer).get(cust.id)
                                    if c_obj:
                                        s2.delete(c_obj)
                                st.success(f"Customer **{cust.name}** has been removed.")
                                st.rerun()

                    # Customer order history
                    if cust.orders:
                        st.markdown("#### Order History")
                        for o in sorted(cust.orders, key=lambda x: x.created_at or datetime.min, reverse=True):
                            color = get_status_color(o.status)
                            st.markdown(f"""
                            <div style='padding:8px; margin:4px 0; border-left:3px solid {color};
                                        background:rgba(255,255,255,0.03); border-radius:4px;'>
                                <strong>{o.order_number}</strong> &mdash;
                                <span style='color:{color}'>&#9679; {o.status}</span> &mdash;
                                {format_currency(o.total_amount)} &mdash;
                                {o.created_at.strftime('%Y-%m-%d') if o.created_at else ''}
                            </div>
                            """, unsafe_allow_html=True)
            else:
                st.info("No customers found.")

    # ── Tab 4: Customer Portal Simulation ──
    with tab4:
        st.markdown("### Customer Portal (Simulation)")
        st.caption("Simulate what your customer sees when checking their order status")

        with get_session() as session:
            customers = get_all_customers(session)
            if customers:
                cust_names = [c.name for c in customers]
                portal_cust = st.selectbox("Select Customer to View", cust_names, key="portal_cust")

                cust = None
                for c in customers:
                    if c.name == portal_cust:
                        cust = c
                        break

                if cust and cust.orders:
                    st.divider()
                    st.markdown(f"#### Welcome, {cust.name}!")
                    st.write("Here are your orders:")

                    for o in sorted(cust.orders, key=lambda x: x.created_at or datetime.min, reverse=True):
                        color = get_status_color(o.status)
                        with st.expander(f"Order {o.order_number} — {o.status} — {format_currency(o.total_amount)}"):
                            st.markdown(f"**Status:** <span style='color:{color}'>&#9679; {o.status}</span>",
                                        unsafe_allow_html=True)
                            st.write(f"**Total:** {format_currency(o.total_amount)}")
                            st.write(f"**Paid:** {format_currency(o.amount_paid)}")
                            st.write(f"**Balance:** {format_currency(o.balance)}")
                            st.write(f"**Due Date:** {o.due_date or 'Not set'}")

                            if o.items:
                                st.markdown("**Items:**")
                                for item in o.items:
                                    st.write(f"- {item.description or (item.product.name if item.product else 'Item')} "
                                             f"x{item.quantity} = {format_currency(item.subtotal)}")

                            # File upload for customer
                            st.divider()
                            uploaded = st.file_uploader(
                                f"Upload file for Order {o.order_number}",
                                type=['png', 'jpg', 'jpeg', 'pdf'],
                                key=f"portal_upload_{o.id}"
                            )
                            if uploaded:
                                from utils import save_uploaded_file
                                path = save_uploaded_file(uploaded, 'designs')
                                with get_session() as s2:
                                    order_obj = s2.query(Order).get(o.id)
                                    if order_obj:
                                        order_obj.design_file = path
                                st.success("File uploaded successfully!")
                elif cust:
                    st.info(f"No orders found for {cust.name}.")
            else:
                st.info("No customers in the system yet.")


# ═══════════════════════════════════════════════════════════════════════════
# PRODUCTION TRACKING
# ═══════════════════════════════════════════════════════════════════════════

def show_production():
    st.markdown("## Production Floor")
    st.caption("Track order progress through production stages")

    with get_session() as session:
        active_orders = get_orders(session)
        active = [o for o in active_orders if o.status not in ('Completed', 'Cancelled')]

        if not active:
            st.info("No active orders in production.")
            return

        # Production board - stage counts
        stages = ['Received', 'Design Proof', 'Production', 'Finishing/QC', 'Ready for Pickup']

        stage_counts = {}
        for s in stages:
            stage_counts[s] = len([o for o in active if o.status == s])

        # Stage count cards
        cols = st.columns(len(stages))
        for i, stage in enumerate(stages):
            with cols[i]:
                color = get_status_color(stage)
                st.markdown(f"""
                <div style='text-align:center; padding:10px; border-bottom:3px solid {color};
                            margin-bottom:10px; background:rgba(255,255,255,0.03); border-radius:8px;'>
                    <strong style='font-size:0.8rem;'>{stage}</strong><br/>
                    <span style='font-size:1.8rem; font-weight:700; color:{color};'>{stage_counts[stage]}</span>
                </div>
                """, unsafe_allow_html=True)

        st.divider()

        # Show jobs grouped by stage
        for stage in stages:
            stage_orders = [o for o in active if o.status == stage]
            if stage_orders:
                color = get_status_color(stage)
                st.markdown(f"### {stage} ({len(stage_orders)})")

                for order in stage_orders:
                    with st.expander(
                        f"{order.order_number} — {order.customer.name if order.customer else 'Walk-in'}"
                        f"{'  RUSH' if order.is_rush else ''}"
                    ):
                        c1, c2, c3 = st.columns(3)
                        with c1:
                            st.write(f"**Total:** {format_currency(order.total_amount)}")
                            st.write(f"**Priority:** {order.priority}")
                            if order.is_rush:
                                st.warning("Rush Job")
                        with c2:
                            if order.due_date:
                                days_left = (order.due_date - datetime.now().date()).days
                                due_color = '#e74c3c' if days_left < 1 else '#f39c12' if days_left < 3 else '#27ae60'
                                st.markdown(f"**Due:** <span style='color:{due_color}'>{order.due_date} ({days_left}d)</span>",
                                            unsafe_allow_html=True)
                            else:
                                st.write("**Due:** Not set")
                            st.write(f"**Proof Approved:** {'Yes' if order.proof_approved else 'No'}")
                        with c3:
                            if order.items:
                                for item in order.items[:3]:
                                    st.write(f"- {item.product.name if item.product else item.description or 'Item'} x{item.quantity}")

                        # Production timeline
                        if order.production_stages:
                            st.markdown("**Progress:**")
                            for ps in order.production_stages:
                                icon = "done" if ps.completed_at else "active"
                                st.write(f"{'[Done]' if ps.completed_at else '[Active]'} {ps.stage}"
                                         f" — {ps.started_at.strftime('%m/%d %H:%M') if ps.started_at else ''}")

                        # Move to next stage buttons
                        st.divider()
                        current_idx = stages.index(stage) if stage in stages else 0

                        move_cols = st.columns(3)
                        if current_idx < len(stages) - 1:
                            next_stage = stages[current_idx + 1]
                            with move_cols[0]:
                                if st.button(f"Move to {next_stage}", key=f"move_next_{order.id}",
                                             type="primary", width='stretch'):
                                    with get_session() as s2:
                                        update_order_status(s2, order.id, next_stage)
                                    st.success(f"Moved to {next_stage}!")
                                    st.rerun()

                        if stage == 'Ready for Pickup':
                            with move_cols[1]:
                                if st.button("Mark Completed", key=f"mark_complete_{order.id}",
                                             type="primary", width='stretch'):
                                    with get_session() as s2:
                                        update_order_status(s2, order.id, 'Completed')
                                    st.success("Order completed!")
                                    st.rerun()

                        with move_cols[-1]:
                            if st.button("Cancel Order", key=f"cancel_{order.id}",
                                         width='stretch'):
                                with get_session() as s2:
                                    update_order_status(s2, order.id, 'Cancelled')
                                st.warning("Order cancelled.")
                                st.rerun()


# ═══════════════════════════════════════════════════════════════════════════
# NOTIFICATIONS
# ═══════════════════════════════════════════════════════════════════════════

def show_notifications():
    st.markdown("## Notifications")
    st.caption("Send email and SMS notifications to customers")

    tab1, tab2 = st.tabs(["Send Notification", "Notification History"])

    # ── Tab 1: Send ──
    with tab1:
        st.markdown("### Send Customer Notification")

        with get_session() as session:
            orders = get_orders(session)
            customers = get_all_customers(session)

        if not orders and not customers:
            st.info("No orders or customers found. Create some first.")
            return

        # Select notification mode
        notif_mode = st.radio("Notification For", ["Order Update", "General Message"],
                              horizontal=True, key="notif_mode")

        if notif_mode == "Order Update" and orders:
            col1, col2 = st.columns(2)
            with col1:
                order_labels = [f"{o.order_number} — {o.customer.name if o.customer else 'Walk-in'}" for o in orders]
                sel_idx = st.selectbox("Select Order", range(len(order_labels)),
                                       format_func=lambda i: order_labels[i],
                                       key="notif_order")
                sel_order = orders[sel_idx]
            with col2:
                notif_type = st.selectbox("Send Via", ["Email", "SMS"], key="notif_type")

            # Template selection
            template_type = st.selectbox("Message Template", [
                "status_update", "proof_ready", "ready_pickup", "payment_received"
            ], format_func=lambda x: x.replace('_', ' ').title(), key="notif_template")

            customer = sel_order.customer
            template = get_order_notification_template(sel_order, customer, template_type)

            subject = st.text_input("Subject", value=template['subject'], key="notif_subject")
            message = st.text_area("Message", value=template['body'], height=200, key="notif_message")

            if customer:
                if notif_type == "Email":
                    st.info(f"**Sending to:** {customer.email or 'No email on file'}")
                else:
                    st.info(f"**Sending to:** {customer.phone or 'No phone on file'}")

            if st.button("Send Notification", type="primary",
                         width='stretch', key="notif_send"):
                success = False
                result_msg = ""
                notif_type_val = notif_type.lower()

                if notif_type == "Email":
                    if customer and customer.email:
                        success, result_msg = send_email(customer.email, subject, message)
                    else:
                        result_msg = "No email address on file. Notification logged but not sent."
                else:
                    if customer and customer.phone:
                        success, result_msg = send_sms(customer.phone, message)
                    else:
                        result_msg = "No phone number on file. Notification logged but not sent."

                # Record notification
                with get_session() as session:
                    create_notification(
                        session,
                        order_id=sel_order.id,
                        customer_id=customer.id if customer else None,
                        notification_type=notif_type_val,
                        subject=subject,
                        message=message,
                        status='Sent' if success else 'Logged',
                    )

                if success:
                    st.success(result_msg)
                else:
                    st.warning(f"{result_msg}\n\nNotification has been logged in the system.")

        elif notif_mode == "General Message":
            # General message to any customer
            if customers:
                col1, col2 = st.columns(2)
                with col1:
                    cust_names = [c.name for c in customers]
                    sel_cust_name = st.selectbox("Select Customer", cust_names, key="notif_gen_cust")
                    sel_cust = None
                    for c in customers:
                        if c.name == sel_cust_name:
                            sel_cust = c
                            break
                with col2:
                    notif_type = st.selectbox("Send Via", ["Email", "SMS"], key="notif_gen_type")

                subject = st.text_input("Subject", value="Message from JAD PRINTING SHOP",
                                        key="notif_gen_subject")
                message = st.text_area("Message", height=200, key="notif_gen_message")

                if sel_cust:
                    if notif_type == "Email":
                        st.info(f"**Sending to:** {sel_cust.email or 'No email on file'}")
                    else:
                        st.info(f"**Sending to:** {sel_cust.phone or 'No phone on file'}")

                if st.button("Send Message", type="primary",
                             width='stretch', key="notif_gen_send"):
                    success = False
                    result_msg = ""
                    notif_type_val = notif_type.lower()

                    if notif_type == "Email" and sel_cust and sel_cust.email:
                        success, result_msg = send_email(sel_cust.email, subject, message)
                    elif notif_type == "SMS" and sel_cust and sel_cust.phone:
                        success, result_msg = send_sms(sel_cust.phone, message)
                    else:
                        result_msg = "Contact info missing. Notification logged but not sent."

                    with get_session() as session:
                        create_notification(
                            session,
                            customer_id=sel_cust.id if sel_cust else None,
                            notification_type=notif_type_val,
                            subject=subject,
                            message=message,
                            status='Sent' if success else 'Logged',
                        )

                    if success:
                        st.success(result_msg)
                    else:
                        st.warning(f"{result_msg}\n\nNotification has been logged.")
            else:
                st.info("No customers found.")
        else:
            st.info("No orders found. Create an order first to send order updates.")

    # ── Tab 2: History ──
    with tab2:
        st.markdown("### Notification History")

        with get_session() as session:
            notifications = get_notifications(session, limit=50)

            if notifications:
                data = []
                for n in notifications:
                    data.append({
                        "Date": n.sent_at.strftime('%Y-%m-%d %H:%M') if n.sent_at else "",
                        "Type": (n.notification_type or "").upper(),
                        "Order": n.order.order_number if n.order else "—",
                        "Customer": n.customer.name if n.customer else "—",
                        "Subject": n.subject or "",
                        "Status": n.status,
                    })
                st.dataframe(pd.DataFrame(data), width='stretch', hide_index=True)
            else:
                st.info("No notifications sent yet.")
